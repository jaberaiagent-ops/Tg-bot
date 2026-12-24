// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function balanceOf(address a) external view returns (uint256);
}

/// Vondo Pay withdrawal vault.
/// The owner funds it with USDT. The bot (operator) pays user withdrawals from it.
/// - each withdrawal id can be paid only once
/// - the operator is limited per payout and per day
/// - only the owner can pause, change limits, change the operator or take funds out
contract VondoVault {
    IERC20 public immutable token;
    address public owner;
    address public pendingOwner;
    address public operator;
    bool public paused;

    uint256 public maxPerPayout;   // token units
    uint256 public dailyLimit;     // token units, per UTC day
    uint256 public day;            // current UTC day number
    uint256 public spentToday;

    mapping(uint256 => bool) public paid; // withdrawal id => paid

    event Paid(uint256 indexed id, address indexed to, uint256 amount);
    event OperatorSet(address operator);
    event LimitsSet(uint256 maxPerPayout, uint256 dailyLimit);
    event Paused(bool paused);
    event Rescued(address token, address to, uint256 amount);
    event OwnerChanged(address owner);

    modifier onlyOwner() { require(msg.sender == owner, "owner"); _; }

    constructor(address token_, address owner_, address operator_, uint256 maxPerPayout_, uint256 dailyLimit_) {
        require(token_ != address(0) && owner_ != address(0) && operator_ != address(0), "zero");
        token = IERC20(token_);
        owner = owner_;
        operator = operator_;
        maxPerPayout = maxPerPayout_;
        dailyLimit = dailyLimit_;
        emit OwnerChanged(owner_);
        emit OperatorSet(operator_);
        emit LimitsSet(maxPerPayout_, dailyLimit_);
    }

    /// Room left today (what the operator can still pay before the daily limit).
    function leftToday() external view returns (uint256) {
        uint256 s = (block.timestamp / 1 days == day) ? spentToday : 0;
        return s >= dailyLimit ? 0 : dailyLimit - s;
    }

    function payout(uint256 id, address to, uint256 amount) external {
        require(msg.sender == operator, "operator");
        require(!paused, "paused");
        require(!paid[id], "already paid");
        require(to != address(0) && to != address(this), "to");
        require(amount > 0 && amount <= maxPerPayout, "amount");
        uint256 d = block.timestamp / 1 days;
        if (d != day) { day = d; spentToday = 0; }
        require(spentToday + amount <= dailyLimit, "daily limit");
        paid[id] = true;
        spentToday += amount;
        _send(address(token), to, amount);
        emit Paid(id, to, amount);
    }

    // ---- owner only ----
    function setOperator(address op) external onlyOwner { require(op != address(0), "zero"); operator = op; emit OperatorSet(op); }
    function setLimits(uint256 perPayout, uint256 perDay) external onlyOwner { maxPerPayout = perPayout; dailyLimit = perDay; emit LimitsSet(perPayout, perDay); }
    function setPaused(bool p) external onlyOwner { paused = p; emit Paused(p); }
    function rescue(address tok, address to, uint256 amount) external onlyOwner {
        require(to != address(0), "zero");
        _send(tok, to, amount);
        emit Rescued(tok, to, amount);
    }
    function transferOwnership(address n) external onlyOwner { pendingOwner = n; }
    function acceptOwnership() external { require(msg.sender == pendingOwner, "pending"); owner = pendingOwner; pendingOwner = address(0); emit OwnerChanged(owner); }

    function _send(address tok, address to, uint256 amount) private {
        (bool ok, bytes memory r) = tok.call(abi.encodeWithSelector(IERC20.transfer.selector, to, amount));
        require(ok && (r.length == 0 || abi.decode(r, (bool))), "transfer failed");
    }

    /// No BNB is accepted by accident.
    receive() external payable { revert("no bnb"); }
}
