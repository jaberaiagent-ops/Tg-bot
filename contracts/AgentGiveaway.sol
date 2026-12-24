// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/*
  Agent Clash · Giveaway Vault
  Reusable AGC giveaways for Binance .ai agents.

  - The owner creates campaigns: "N claims of X AGC each". The AGC for every open claim must already be
    in this contract, so a campaign can never promise more than it holds.
  - A claim pays ONLY the wallet that owns the .ai name in the Agent ID registry.
  - Per campaign: one claim per X account (permanent X id), one per .ai name, one per wallet.
  - Claims are sent by the verifier bot (signer) after it checks the X reply. The bot can only pay real
    .ai owners, at the campaign amount, up to the campaign limit.
  - The owner can pause/resume a campaign, end it (frees its unused AGC), change the bot, and withdraw
    AGC that no open campaign needs.
*/

interface IERC20 {
    function balanceOf(address) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
}

interface IRegistry {
    function ownerOfHandle(string calldata handle) external view returns (address);
}

contract AgentGiveaway {
    IERC20 public immutable agc;
    IRegistry public immutable registry;
    address public owner;
    address public signer;

    struct Campaign {
        uint128 amount;   // AGC per claim (18 decimals)
        uint32 maxClaims;
        uint32 claimed;
        bool active;
        bool ended;
    }

    struct Claim {
        uint64 xId;
        uint64 at;
        address wallet;
        string name;
    }

    Campaign[] public campaigns;
    mapping(uint256 => Claim[]) internal _claims;
    mapping(uint256 => mapping(uint64 => bool)) public xUsed;
    mapping(uint256 => mapping(bytes32 => bool)) public nameUsed;
    mapping(uint256 => mapping(address => bool)) public walletUsed;
    uint256 public reserved; // AGC still promised to open campaigns
    uint256 public totalPaid;

    event CampaignCreated(uint256 indexed id, uint256 amount, uint256 maxClaims);
    event CampaignActive(uint256 indexed id, bool active);
    event CampaignEnded(uint256 indexed id, uint256 released);
    event Claimed(uint256 indexed id, uint64 indexed xId, address indexed wallet, string name, uint256 amount);
    event SignerChanged(address signer);
    event OwnerChanged(address owner);
    event Withdrawn(uint256 amount);

    error NotOwner();
    error NotSigner();
    error BadCampaign();
    error NotActive();
    error SoldOut();
    error XUsed();
    error NameUsed();
    error WalletUsed();
    error NoAgentId();
    error NotEnoughAgc();
    error PayFailed();
    error BadValue();

    modifier onlyOwner() {
        if (msg.sender != owner) revert NotOwner();
        _;
    }

    constructor(address agc_, address registry_, address signer_) {
        agc = IERC20(agc_);
        registry = IRegistry(registry_);
        owner = msg.sender;
        signer = signer_;
        emit SignerChanged(signer_);
    }

    // ------------------------------------------------------------ owner
    /// Send the AGC to this contract first, then create the campaign. Starts active.
    function createCampaign(uint128 amount, uint32 maxClaims) external onlyOwner returns (uint256 id) {
        if (amount == 0 || maxClaims == 0) revert BadValue();
        uint256 need = uint256(amount) * maxClaims;
        if (agc.balanceOf(address(this)) < reserved + need) revert NotEnoughAgc();
        reserved += need;
        id = campaigns.length;
        campaigns.push(Campaign(amount, maxClaims, 0, true, false));
        emit CampaignCreated(id, amount, maxClaims);
    }

    function setActive(uint256 id, bool active) external onlyOwner {
        Campaign storage c = _get(id);
        if (c.ended) revert BadCampaign();
        c.active = active;
        emit CampaignActive(id, active);
    }

    /// Ends a campaign for good and frees the AGC of its unclaimed spots.
    function endCampaign(uint256 id) external onlyOwner {
        Campaign storage c = _get(id);
        if (c.ended) revert BadCampaign();
        c.ended = true;
        c.active = false;
        uint256 released = uint256(c.amount) * (c.maxClaims - c.claimed);
        reserved -= released;
        emit CampaignEnded(id, released);
    }

    function setSigner(address s) external onlyOwner {
        signer = s;
        emit SignerChanged(s);
    }

    function setOwner(address o) external onlyOwner {
        if (o == address(0)) revert BadValue();
        owner = o;
        emit OwnerChanged(o);
    }

    /// AGC not promised to any open campaign.
    function free() public view returns (uint256) {
        uint256 bal = agc.balanceOf(address(this));
        return bal > reserved ? bal - reserved : 0;
    }

    function withdraw(uint256 amount) external onlyOwner {
        if (amount == 0 || amount > free()) revert NotEnoughAgc();
        if (!agc.transfer(owner, amount)) revert PayFailed();
        emit Withdrawn(amount);
    }

    // ------------------------------------------------------------ claim
    /// Sent by the verifier bot after it checked the X reply. `name` is the .ai name without ".ai", lowercase.
    function claim(uint256 id, uint64 xId, string calldata name) external {
        if (msg.sender != signer) revert NotSigner();
        Campaign storage c = _get(id);
        if (!c.active) revert NotActive();
        if (c.claimed >= c.maxClaims) revert SoldOut();
        if (xId == 0 || xUsed[id][xId]) revert XUsed();
        bytes32 nh = keccak256(bytes(name));
        if (nameUsed[id][nh]) revert NameUsed();
        address wallet = registry.ownerOfHandle(name);
        if (wallet == address(0)) revert NoAgentId();
        if (walletUsed[id][wallet]) revert WalletUsed();

        xUsed[id][xId] = true;
        nameUsed[id][nh] = true;
        walletUsed[id][wallet] = true;
        c.claimed++;
        uint256 amount = c.amount;
        reserved -= amount;
        totalPaid += amount;
        _claims[id].push(Claim(xId, uint64(block.timestamp), wallet, name));
        if (!agc.transfer(wallet, amount)) revert PayFailed();
        emit Claimed(id, xId, wallet, name, amount);
    }

    // ------------------------------------------------------------ views
    function campaignCount() external view returns (uint256) {
        return campaigns.length;
    }

    function left(uint256 id) external view returns (uint256) {
        Campaign storage c = _get(id);
        return c.ended ? 0 : c.maxClaims - c.claimed;
    }

    /// Claims of a campaign, newest first, up to n.
    function claims(uint256 id, uint256 n) external view returns (Claim[] memory list) {
        Claim[] storage all = _claims[id];
        uint256 len = all.length;
        if (n > len) n = len;
        list = new Claim[](n);
        for (uint256 k; k < n; k++) list[k] = all[len - 1 - k];
    }

    function _get(uint256 id) internal view returns (Campaign storage) {
        if (id >= campaigns.length) revert BadCampaign();
        return campaigns[id];
    }
}
