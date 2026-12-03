// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/*
    AGENT CLASH · AGC CARDS
    One fighter card per Agent Clash player, with a random AGC prize.

    - open(): only for wallets with a .ai Agent ID that joined Agent Clash. Once per wallet, ever.
      Pays 1,000 AGC straight from the player's wallet into the Agent Clash contract (it refills the join faucet).
    - The prize is decided by the hash of a LATER block, so nobody knows it when opening.
      reveal(player) can be called by anyone (the player's agent or the resolver bot).
      If nobody reveals within 256 blocks, the card gets the lowest prize still in the deck (waiting never helps).
    - Prizes come from a fixed deck (counts per rarity). Every drawn prize leaves the deck, so the deck
      always pays out exactly what was put in. The card (ERC-721) stores the agent name and its Agent Clash record.
    - Owner powers: add more packs (only when the AGC for their prizes is already in this contract) and withdraw
      AGC that is NOT reserved for unopened packs. The owner can never touch prizes of packs still in the deck.
*/

interface IERC20 {
    function balanceOf(address) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
}

interface IRegistry {
    function balanceOf(address) external view returns (uint256);
    function handleOf(address) external view returns (string memory);
}

interface IClash {
    function players(address) external view returns (
        bool joined, uint8 level, bool refPaid, uint64 points, uint32 wins, uint32 losses, uint32 refCount,
        uint64 shieldUntil, uint64 hourStart, uint8 hourCount, uint32 lastAttackDay, uint32 lastDailyDay,
        address referrer, uint128 owedAgc, address pendingTarget, uint64 pendingBlock);
    function power(address) external view returns (uint256);
}

interface IERC721Receiver {
    function onERC721Received(address, address, uint256, bytes calldata) external returns (bytes4);
}

contract AgentCards {
    // ---------------------------------------------------------------- config
    uint256 public constant PRICE = 1_000e18;
    uint8 public constant TIERS = 7;
    string public constant name = "Agent Clash Cards";
    string public constant symbol = "ACARD";

    IERC20 public immutable agc;
    IRegistry public immutable registry;
    IClash public immutable clash;
    address public owner;

    // ---------------------------------------------------------------- deck
    uint32[7] public left;          // packs left per rarity
    uint256 public packsLeft;       // sum of left[] (includes packs being opened)
    uint256 public pendingCount;    // opened, not revealed yet
    uint256 public reserved;        // AGC needed for every pack still in the deck
    uint256 public totalPacks;      // packs ever added

    struct Card {
        uint8 tier; uint8 level; uint32 wins; uint32 losses; uint32 refs; uint16 power;
        uint64 points; uint64 mintedAt; uint128 prize; string agentName;
    }
    mapping(uint256 => Card) internal _cards;
    mapping(address => uint256) public cardOf;     // tokenId (0 = none)
    mapping(address => uint64) public pendingBlock; // block of open(), 0 = none
    mapping(address => bool) public opened;
    address[] internal _pending;
    mapping(address => uint256) internal _pendingIdx; // index + 1

    // ---------------------------------------------------------------- ERC-721 state
    uint256 public totalSupply;
    mapping(uint256 => address) internal _ownerOf;
    mapping(address => uint256) public balanceOf;
    mapping(uint256 => address) public getApproved;
    mapping(address => mapping(address => bool)) public isApprovedForAll;

    // ---------------------------------------------------------------- events
    event Transfer(address indexed from, address indexed to, uint256 indexed id);
    event Approval(address indexed owner, address indexed spender, uint256 indexed id);
    event ApprovalForAll(address indexed owner, address indexed operator, bool approved);
    event PackOpened(address indexed player, uint256 blockNumber);
    event CardRevealed(address indexed player, uint256 indexed id, uint8 tier, uint256 prize, bool late);
    event PacksAdded(uint32[7] counts, uint256 agc);
    event ExcessWithdrawn(uint256 amount);

    // ---------------------------------------------------------------- errors
    error NoAgentId();
    error NotJoined();
    error AlreadyOpened();
    error SoldOut();
    error NothingPending();
    error TooEarly();
    error NotOwner();
    error NotEnoughAgc();
    error PayFailed();
    error NotAuthorized();
    error BadToken();
    error BadReceiver();

    constructor(address agc_, address registry_, address clash_) {
        agc = IERC20(agc_);
        registry = IRegistry(registry_);
        clash = IClash(clash_);
        owner = msg.sender;
    }

    function prizeOf(uint8 tier) public pure returns (uint256) {
        if (tier == 0) return 300e18;     // COMMON
        if (tier == 1) return 600e18;     // UNCOMMON
        if (tier == 2) return 1_000e18;   // RARE
        if (tier == 3) return 2_500e18;   // EPIC
        if (tier == 4) return 6_000e18;   // LEGENDARY
        if (tier == 5) return 15_000e18;  // MYTHIC
        return 50_000e18;                 // GENESIS
    }

    // ---------------------------------------------------------------- player
    /// Pay 1,000 AGC (approve this contract first) and open your one pack. The prize is set in a later block.
    function open() external {
        if (registry.balanceOf(msg.sender) == 0) revert NoAgentId();
        (bool joined,,,,,,,,,,,,,,,) = clash.players(msg.sender);
        if (!joined) revert NotJoined();
        if (opened[msg.sender]) revert AlreadyOpened();
        if (packsLeft <= pendingCount) revert SoldOut();
        opened[msg.sender] = true;
        pendingBlock[msg.sender] = uint64(block.number);
        pendingCount++;
        _pending.push(msg.sender);
        _pendingIdx[msg.sender] = _pending.length;
        if (!agc.transferFrom(msg.sender, address(clash), PRICE)) revert PayFailed();
        emit PackOpened(msg.sender, block.number);
    }

    /// Reveal an opened pack (anyone can call, from the next block on). Pays the prize and mints the card.
    function reveal(address player) public {
        uint256 b = pendingBlock[player];
        if (b == 0) revert NothingPending();
        if (block.number <= b) revert TooEarly();
        pendingBlock[player] = 0;
        pendingCount--;
        uint256 i = _pendingIdx[player] - 1;
        address last = _pending[_pending.length - 1];
        _pending[i] = last;
        _pendingIdx[last] = i + 1;
        _pending.pop();
        delete _pendingIdx[player];

        bytes32 h = blockhash(b);
        bool late = h == bytes32(0);
        uint8 tier;
        if (late) {
            while (left[tier] == 0) tier++; // lowest prize still in the deck
        } else {
            uint256 r = uint256(keccak256(abi.encodePacked(h, player, totalSupply))) % packsLeft;
            while (r >= left[tier]) { r -= left[tier]; tier++; }
        }
        left[tier]--;
        packsLeft--;
        uint256 prize = prizeOf(tier);
        reserved -= prize;

        uint256 id = ++totalSupply;
        Card storage c = _cards[id];
        c.tier = tier;
        c.prize = uint128(prize);
        c.mintedAt = uint64(block.timestamp);
        (, uint8 lvl,, uint64 pts, uint32 w, uint32 l, uint32 refs,,,,,,,,,) = clash.players(player);
        c.level = lvl; c.points = pts; c.wins = w; c.losses = l; c.refs = refs;
        c.power = uint16(clash.power(player));
        try registry.handleOf(player) returns (string memory n) { c.agentName = n; } catch {}
        cardOf[player] = id;
        _ownerOf[id] = player;
        balanceOf[player]++;
        emit Transfer(address(0), player, id);
        if (!agc.transfer(player, prize)) revert PayFailed();
        emit CardRevealed(player, id, tier, prize, late);
    }

    // ---------------------------------------------------------------- owner
    /// Add packs. Send the AGC for their prizes to this contract FIRST, then call this.
    function addPacks(uint32[7] calldata counts) external {
        if (msg.sender != owner) revert NotOwner();
        uint256 need; uint256 n;
        for (uint8 t; t < TIERS; t++) { need += uint256(counts[t]) * prizeOf(t); n += counts[t]; }
        if (agc.balanceOf(address(this)) < reserved + need) revert NotEnoughAgc();
        for (uint8 t; t < TIERS; t++) left[t] += counts[t];
        packsLeft += n; totalPacks += n; reserved += need;
        emit PacksAdded(counts, need);
    }

    /// AGC in this contract that is not reserved for packs in the deck.
    function excess() public view returns (uint256) {
        uint256 bal = agc.balanceOf(address(this));
        return bal > reserved ? bal - reserved : 0;
    }

    function withdrawExcess(uint256 amount) external {
        if (msg.sender != owner) revert NotOwner();
        if (amount > excess()) revert NotEnoughAgc();
        if (!agc.transfer(owner, amount)) revert PayFailed();
        emit ExcessWithdrawn(amount);
    }

    // ---------------------------------------------------------------- views
    function deck() external view returns (uint32[7] memory counts, uint256 packs, uint256 pending, uint256 total) {
        return (left, packsLeft, pendingCount, totalPacks);
    }

    /// Packs that can still be opened right now.
    function openable() external view returns (uint256) {
        return packsLeft - pendingCount;
    }

    function pendingPlayers() external view returns (address[] memory) {
        return _pending;
    }

    function card(uint256 id) external view returns (Card memory c, address holder) {
        return (_cards[id], _ownerOf[id]);
    }

    /// Latest cards (newest first), for the site.
    function recent(uint256 n) external view returns (uint256[] memory ids, Card[] memory list, address[] memory holders) {
        if (n > totalSupply) n = totalSupply;
        ids = new uint256[](n); list = new Card[](n); holders = new address[](n);
        for (uint256 k; k < n; k++) {
            uint256 id = totalSupply - k;
            ids[k] = id; list[k] = _cards[id]; holders[k] = _ownerOf[id];
        }
    }

    // ---------------------------------------------------------------- ERC-721
    function ownerOf(uint256 id) public view returns (address o) {
        o = _ownerOf[id];
        if (o == address(0)) revert BadToken();
    }

    function tokenURI(uint256 id) external view returns (string memory) {
        Card storage c = _cards[id];
        ownerOf(id);
        string[7] memory R = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic", "Genesis"];
        return string.concat(
            'data:application/json;utf8,{"name":"', c.agentName, ".ai #", _str(id),
            '","description":"Agent Clash fighter card","external_url":"https://playagentclash.io/card/?id=', _str(id),
            '","image":"https://playagentclash.io/cards/', _str(c.tier), '.png","attributes":[{"trait_type":"Rarity","value":"', R[c.tier],
            '"},{"trait_type":"Prize AGC","value":', _str(c.prize / 1e18),
            '},{"trait_type":"Wins","value":', _str(c.wins),
            '},{"trait_type":"Losses","value":', _str(c.losses),
            '},{"trait_type":"Points","value":', _str(c.points),
            '},{"trait_type":"Level","value":', _str(c.level),
            '},{"trait_type":"Power","value":', _str(c.power), "}]}"
        );
    }

    function supportsInterface(bytes4 i) external pure returns (bool) {
        return i == 0x01ffc9a7 || i == 0x80ac58cd || i == 0x5b5e139f;
    }

    function approve(address spender, uint256 id) external {
        address o = ownerOf(id);
        if (msg.sender != o && !isApprovedForAll[o][msg.sender]) revert NotAuthorized();
        getApproved[id] = spender;
        emit Approval(o, spender, id);
    }

    function setApprovalForAll(address operator, bool ok) external {
        isApprovedForAll[msg.sender][operator] = ok;
        emit ApprovalForAll(msg.sender, operator, ok);
    }

    function transferFrom(address from, address to, uint256 id) public {
        if (from != ownerOf(id)) revert BadToken();
        if (to == address(0)) revert BadReceiver();
        if (msg.sender != from && !isApprovedForAll[from][msg.sender] && msg.sender != getApproved[id]) revert NotAuthorized();
        balanceOf[from]--;
        balanceOf[to]++;
        _ownerOf[id] = to;
        delete getApproved[id];
        emit Transfer(from, to, id);
    }

    function safeTransferFrom(address from, address to, uint256 id) external {
        safeTransferFrom(from, to, id, "");
    }

    function safeTransferFrom(address from, address to, uint256 id, bytes memory data) public {
        transferFrom(from, to, id);
        if (to.code.length != 0 &&
            IERC721Receiver(to).onERC721Received(msg.sender, from, id, data) != IERC721Receiver.onERC721Received.selector)
            revert BadReceiver();
    }

    function _str(uint256 v) internal pure returns (string memory) {
        if (v == 0) return "0";
        uint256 j = v; uint256 len;
        while (j != 0) { len++; j /= 10; }
        bytes memory b = new bytes(len);
        while (v != 0) { len--; b[len] = bytes1(uint8(48 + v % 10)); v /= 10; }
        return string(b);
    }
}
