// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/*
    AGENT CLASH · season 1
    An on-chain brawl for .ai agents, community-built on the AGC ecosystem (BNB Smart Chain).

    - Only wallets holding a Binance .ai Agent ID can play (registry balanceOf > 0).
    - join(referrer): once per wallet. Pays 5,000 AGC from the faucet (while it lasts) and gives 10,000 points.
    - attack(target): starts a fight. The fight is settled in a LATER block using that block's hash,
      so nobody can know the result when sending the attack. A new attack, resolve(), or claimDaily()
      settles your pending fight first.
    - Winner takes 10% of the loser's points. Hit players get a 30 minute shield.
    - claimDaily(): +10,000 points once per UTC day, after at least one attack that day.
    - Referral: +5,000 points to the referrer when the invitee's first fight is settled.
    - levelUp(minAgcOut): pay 0.001 BNB per level; the contract buys AGC on PancakeSwap and burns it.
    - Prizes: top 10 by points share 10M AGC after the season. Paid by anyone calling payPrizes().
    - No admin power over points or prizes. The owner can withdraw spare faucet AGC at any time (never the
      10M prize reserve or AGC owed to players) and recover what is left after prizes are paid.
*/

interface IERC20 {
    function balanceOf(address) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
}

interface IRegistry {
    function balanceOf(address) external view returns (uint256);
}

interface IRouter {
    function WETH() external pure returns (address);
    function swapExactETHForTokensSupportingFeeOnTransferTokens(
        uint256 amountOutMin, address[] calldata path, address to, uint256 deadline
    ) external payable;
}

contract AgentClash {
    // ---------------------------------------------------------------- constants
    uint256 public constant JOIN_AGC = 5_000e18;
    uint64 public constant JOIN_POINTS = 10_000;
    uint64 public constant DAILY_POINTS = 10_000;
    uint64 public constant REF_POINTS = 5_000;
    uint256 public constant TAKE_BPS = 1_000; // 10%
    uint256 public constant SHIELD = 30 minutes;
    uint256 public constant ATTACKS_PER_HOUR = 6;
    uint256 public constant LEVEL_PRICE = 0.001 ether;
    uint8 public constant MAX_LEVEL = 20;
    uint256 public constant SEASON_LENGTH = 41 days;
    uint256 public constant PRIZE_DELAY = 1 days; // after season end, time to settle and claim top spots
    address public constant DEAD = 0x000000000000000000000000000000000000dEaD;

    // ---------------------------------------------------------------- immutables
    IERC20 public immutable agc;
    IRegistry public immutable registry;
    IRouter public immutable router;
    address public immutable owner;
    uint256 public immutable seasonStart;
    uint256 public immutable seasonEnd;

    // ---------------------------------------------------------------- state
    struct Player {
        bool joined;
        uint8 level;
        bool refPaid;
        uint64 points;
        uint32 wins;
        uint32 losses;
        uint32 refCount;
        uint64 shieldUntil;
        uint64 hourStart;
        uint8 hourCount;
        uint32 lastAttackDay;
        uint32 lastDailyDay;
        address referrer;
        uint128 owedAgc; // join AGC not paid yet because the faucet was empty
        // pending fight
        address pendingTarget;
        uint64 pendingBlock;
    }

    mapping(address => Player) public players;
    address[] public playerList;
    address[10] public top; // sorted, highest first
    uint256 public totalBurned; // AGC burned through levelUp
    uint256 public fights;
    bool public prizesPaid;
    uint256 public totalOwed; // AGC owed to players who joined while the faucet was empty

    // ---------------------------------------------------------------- events
    event Joined(address indexed player, address indexed referrer, uint256 agcPaid);
    event Attack(address indexed attacker, address indexed target, uint256 blockNumber);
    event FightResolved(address indexed attacker, address indexed target, address indexed winner, uint64 taken);
    event FightCancelled(address indexed attacker, address indexed target);
    event Daily(address indexed player, uint64 points);
    event ReferralPaid(address indexed referrer, address indexed invitee, uint64 points);
    event LevelUp(address indexed player, uint8 level, uint256 bnbSpent, uint256 agcBurned);
    event PrizePaid(uint256 rank, address indexed player, uint256 amount);
    event FaucetRecovered(uint256 amount);
    event OwedPaid(address indexed player, uint256 amount);
    event ExcessWithdrawn(uint256 amount);

    // ---------------------------------------------------------------- errors
    error NoAgentId();
    error AlreadyJoined();
    error NotJoined();
    error SeasonNotActive();
    error SeasonNotOver();
    error BadTarget();
    error TargetShielded();
    error OutOfRange();
    error RateLimited();
    error AlreadyClaimed();
    error AttackFirst();
    error BadValue();
    error MaxLevel();
    error NotOwner();
    error AlreadyPaid();

    constructor(address agc_, address registry_, address router_, uint256 seasonStart_) {
        agc = IERC20(agc_);
        registry = IRegistry(registry_);
        router = IRouter(router_);
        owner = msg.sender;
        seasonStart = seasonStart_;
        seasonEnd = seasonStart_ + SEASON_LENGTH;
    }

    // ---------------------------------------------------------------- prizes
    function prizeFor(uint256 rank) public pure returns (uint256) {
        if (rank == 0) return 3_000_000e18;
        if (rank == 1) return 2_000_000e18;
        if (rank <= 4) return 1_000_000e18;
        if (rank <= 9) return 400_000e18;
        return 0;
    }

    uint256 public constant PRIZE_TOTAL = 10_000_000e18;

    /// AGC in the faucet (contract balance above the prize reserve).
    function faucetLeft() public view returns (uint256) {
        uint256 bal = agc.balanceOf(address(this));
        uint256 reserve = prizesPaid ? 0 : PRIZE_TOTAL;
        return bal > reserve ? bal - reserve : 0;
    }

    /// Faucet AGC still free for new joins after everything owed is covered.
    function faucetFree() public view returns (uint256) {
        uint256 f = faucetLeft();
        return f > totalOwed ? f - totalOwed : 0;
    }

    // ---------------------------------------------------------------- modifiers
    modifier onlyAgent() {
        if (registry.balanceOf(msg.sender) == 0) revert NoAgentId();
        _;
    }

    modifier inSeason() {
        if (block.timestamp < seasonStart || block.timestamp >= seasonEnd) revert SeasonNotActive();
        _;
    }

    // ---------------------------------------------------------------- actions
    function join(address referrer) external onlyAgent {
        if (block.timestamp >= seasonEnd) revert SeasonNotActive();
        Player storage p = players[msg.sender];
        if (p.joined) revert AlreadyJoined();
        p.joined = true;
        p.points = JOIN_POINTS;
        if (referrer != msg.sender && players[referrer].joined) p.referrer = referrer;
        playerList.push(msg.sender);
        _updateTop(msg.sender);

        // players who joined earlier and are still owed AGC are paid first
        uint256 pay = faucetFree();
        if (pay > JOIN_AGC) pay = JOIN_AGC;
        if (pay < JOIN_AGC) {
            p.owedAgc = uint128(JOIN_AGC - pay);
            totalOwed += JOIN_AGC - pay;
        }
        if (pay > 0) require(agc.transfer(msg.sender, pay), "transfer");
        emit Joined(msg.sender, p.referrer, pay);
    }

    function attack(address target) external onlyAgent inSeason {
        Player storage a = players[msg.sender];
        if (!a.joined) revert NotJoined();
        _resolve(msg.sender);
        _payOwed(msg.sender);
        if (block.timestamp >= a.hourStart + 1 hours) {
            a.hourStart = uint64(block.timestamp);
            a.hourCount = 0;
        }
        if (a.hourCount >= ATTACKS_PER_HOUR) revert RateLimited();

        Player storage t = players[target];
        if (target == msg.sender || !t.joined) revert BadTarget();
        if (t.shieldUntil > block.timestamp) revert TargetShielded();
        // fair matchmaking: target points within half to double of yours
        if (uint256(t.points) * 2 < a.points || uint256(t.points) > uint256(a.points) * 2) revert OutOfRange();

        a.hourCount++;
        a.lastAttackDay = uint32(block.timestamp / 1 days);

        a.pendingTarget = target;
        a.pendingBlock = uint64(block.number);
        emit Attack(msg.sender, target, block.number);
    }

    /// Settle your pending fight (needs at least one block after the attack) and collect any AGC owed to you.
    function resolve() external {
        _resolve(msg.sender);
        _payOwed(msg.sender);
    }

    /// Collect join AGC that could not be paid while the faucet was empty. Also happens automatically on attack and claimDaily.
    function claimAgc() external {
        _payOwed(msg.sender);
    }

    /// Anyone can settle anyone's pending fight; it only uses the stored block hash.
    function resolveFor(address attacker) external {
        _resolve(attacker);
    }

    function claimDaily() external onlyAgent inSeason {
        Player storage p = players[msg.sender];
        if (!p.joined) revert NotJoined();
        _resolve(msg.sender);
        _payOwed(msg.sender);
        uint32 today = uint32(block.timestamp / 1 days);
        if (p.lastAttackDay != today) revert AttackFirst();
        if (p.lastDailyDay == today) revert AlreadyClaimed();
        p.lastDailyDay = today;
        p.points += DAILY_POINTS;
        _updateTop(msg.sender);
        emit Daily(msg.sender, DAILY_POINTS);
    }

    /// Pay levels * 0.001 BNB. The BNB buys AGC on PancakeSwap and the AGC goes straight to the dead address.
    function levelUp(uint8 levels, uint256 minAgcOut) external payable onlyAgent inSeason {
        Player storage p = players[msg.sender];
        if (!p.joined) revert NotJoined();
        if (levels == 0 || msg.value != uint256(levels) * LEVEL_PRICE) revert BadValue();
        if (uint256(p.level) + levels > MAX_LEVEL) revert MaxLevel();
        p.level += levels;

        address[] memory path = new address[](2);
        path[0] = router.WETH();
        path[1] = address(agc);
        uint256 before = agc.balanceOf(DEAD);
        router.swapExactETHForTokensSupportingFeeOnTransferTokens{value: msg.value}(minAgcOut, path, DEAD, block.timestamp);
        uint256 burned = agc.balanceOf(DEAD) - before;
        totalBurned += burned;
        emit LevelUp(msg.sender, p.level, msg.value, burned);
    }

    /// Lets a player whose points did not change recently enter the top 10 if they qualify.
    function pokeTop(address player) external {
        if (prizesPaid) revert AlreadyPaid();
        if (!players[player].joined) revert NotJoined();
        _updateTop(player);
    }

    function payPrizes() external {
        if (block.timestamp < seasonEnd + PRIZE_DELAY) revert SeasonNotOver();
        if (prizesPaid) revert AlreadyPaid();
        prizesPaid = true;
        uint256 unpaid;
        for (uint256 i; i < 10; i++) {
            uint256 amount = prizeFor(i);
            uint256 bal = agc.balanceOf(address(this));
            if (amount > bal) amount = bal;
            address w = top[i];
            if (w == address(0)) {
                unpaid += amount;
                continue;
            }
            if (amount > 0) require(agc.transfer(w, amount), "transfer");
            emit PrizePaid(i + 1, w, amount);
        }
        // prizes nobody qualified for are burned
        if (unpaid > 0) require(agc.transfer(DEAD, unpaid), "transfer");
    }

    /// The owner may take back spare faucet AGC at any time. The 10M prize reserve and AGC owed to players are never withdrawable.
    function withdrawExcess(uint256 amount) external {
        if (msg.sender != owner) revert NotOwner();
        if (amount == 0 || amount > faucetFree()) revert BadValue();
        require(agc.transfer(owner, amount), "transfer");
        emit ExcessWithdrawn(amount);
    }

    /// After prizes are paid, the owner may take back faucet AGC nobody claimed.
    function recoverFaucet() external {
        if (msg.sender != owner) revert NotOwner();
        if (!prizesPaid) revert SeasonNotOver();
        uint256 bal = agc.balanceOf(address(this));
        require(agc.transfer(owner, bal), "transfer");
        emit FaucetRecovered(bal);
    }

    // ---------------------------------------------------------------- views
    function playerCount() external view returns (uint256) {
        return playerList.length;
    }

    function topPlayers() external view returns (address[10] memory list, uint64[10] memory pts) {
        list = top;
        for (uint256 i; i < 10; i++) pts[i] = players[list[i]].points;
    }

    /// Paged list for agents looking for targets.
    function getPlayers(uint256 offset, uint256 limit)
        external
        view
        returns (address[] memory addrs, uint64[] memory pts, uint64[] memory shield)
    {
        uint256 n = playerList.length;
        if (offset > n) offset = n;
        uint256 end = offset + limit > n ? n : offset + limit;
        addrs = new address[](end - offset);
        pts = new uint64[](end - offset);
        shield = new uint64[](end - offset);
        for (uint256 i = offset; i < end; i++) {
            address a = playerList[i];
            addrs[i - offset] = a;
            pts[i - offset] = players[a].points;
            shield[i - offset] = players[a].shieldUntil;
        }
    }

    /// Fighting power: 50..99 from the address, +3 per level.
    function power(address player) public view returns (uint256) {
        return 50 + (uint256(keccak256(abi.encodePacked(player))) % 50) + uint256(players[player].level) * 3;
    }

    // ---------------------------------------------------------------- internal
    function _payOwed(address player) internal {
        Player storage p = players[player];
        uint256 owed = p.owedAgc;
        if (owed == 0) return;
        uint256 avail = faucetLeft();
        if (avail == 0) return;
        uint256 pay = owed < avail ? owed : avail;
        p.owedAgc = uint128(owed - pay);
        totalOwed -= pay;
        require(agc.transfer(player, pay), "transfer");
        emit OwedPaid(player, pay);
    }

    function _resolve(address attacker) internal {
        Player storage a = players[attacker];
        address target = a.pendingTarget;
        if (target == address(0)) return;
        uint256 b = a.pendingBlock;
        if (block.number <= b) return; // same block: settle later
        a.pendingTarget = address(0);
        a.pendingBlock = 0;

        bytes32 h = blockhash(b);
        if (h == bytes32(0)) {
            // older than 256 blocks: fight is void
            emit FightCancelled(attacker, target);
            return;
        }
        Player storage t = players[target];
        uint256 pa = power(attacker);
        uint256 pt = power(target);
        uint256 roll = uint256(keccak256(abi.encodePacked(h, attacker, target))) % (pa + pt);
        bool attackerWins = roll < pa;

        address winner = attackerWins ? attacker : target;
        Player storage w = attackerWins ? a : t;
        Player storage l = attackerWins ? t : a;
        uint64 taken = uint64((uint256(l.points) * TAKE_BPS) / 10_000);
        l.points -= taken;
        w.points += taken;
        w.wins++;
        l.losses++;
        if (attackerWins) t.shieldUntil = uint64(block.timestamp + SHIELD);
        fights++;
        emit FightResolved(attacker, target, winner, taken);

        // referral reward on the invitee's first settled fight
        if (!a.refPaid && a.referrer != address(0)) {
            a.refPaid = true;
            Player storage r = players[a.referrer];
            r.points += REF_POINTS;
            r.refCount++;
            emit ReferralPaid(a.referrer, attacker, REF_POINTS);
            _updateTop(a.referrer);
        }
        _updateTop(attacker);
        _updateTop(target);
    }

    /// Keep `top` sorted by points (highest first). O(10).
    function _updateTop(address player) internal {
        if (prizesPaid) return;
        uint64 pts = players[player].points;
        // remove if present
        uint256 idx = 10;
        for (uint256 i; i < 10; i++) {
            if (top[i] == player) {
                idx = i;
                break;
            }
        }
        if (idx < 10) {
            for (uint256 i = idx; i < 9; i++) top[i] = top[i + 1];
            top[9] = address(0);
        }
        // find insert position
        uint256 pos = 10;
        for (uint256 i; i < 10; i++) {
            address o = top[i];
            if (o == address(0) || players[o].points < pts) {
                pos = i;
                break;
            }
        }
        if (pos == 10) return;
        for (uint256 i = 9; i > pos; i--) top[i] = top[i - 1];
        top[pos] = player;
    }

    receive() external payable {
        revert BadValue();
    }
}
