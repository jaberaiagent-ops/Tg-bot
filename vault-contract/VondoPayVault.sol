// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/*
 * Vondo Pay withdrawal vault (BNB Smart Chain).
 *
 * - The OWNER (your Bitget wallet, the one that deploys this) puts USDT in and
 *   can take any amount out at any time with ownerWithdraw().
 * - The BOT is only an "operator": it can call payout() to send a user's
 *   withdrawal, and nothing else. It can never take the money for itself
 *   (every payout is limited per transfer), and each withdrawal id
 *   can be paid only once, so a user is never paid twice.
 * - The owner can pause payouts, change the max, or replace the operator.
 */

interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function balanceOf(address who) external view returns (uint256);
}

contract VondoPayVault {
    IERC20 public immutable usdt;
    address public owner;
    address public operator;
    bool public paused;

    uint256 public maxPerPayout;   // e.g. 20 USDT per withdrawal

    mapping(uint256 => bool) public paid;   // withdrawal id -> already paid

    event Payout(uint256 indexed wid, address indexed to, uint256 amount);
    event OwnerWithdraw(address indexed token, address indexed to, uint256 amount);
    event OperatorChanged(address operator);
    event MaxChanged(uint256 maxPerPayout);
    event Paused(bool paused);
    event OwnerChanged(address owner);

    modifier onlyOwner() { require(msg.sender == owner, "not owner"); _; }

    uint256 private _lock = 1;
    modifier nonReentrant() { require(_lock == 1, "busy"); _lock = 2; _; _lock = 1; }

    /// owner_ is passed in (not msg.sender) so the vault can be created
    /// through the standard CREATE2 deployer, which every wallet can call.
    constructor(address usdt_, address operator_, uint256 maxPerPayout_, address owner_) {
        require(usdt_ != address(0), "usdt");
        require(owner_ != address(0), "owner");
        usdt = IERC20(usdt_);
        owner = owner_;
        operator = operator_;
        maxPerPayout = maxPerPayout_;
        emit OwnerChanged(owner_);
        emit OperatorChanged(operator_);
        emit MaxChanged(maxPerPayout_);
    }

    /// The bot sends one user withdrawal. `wid` is the bot's withdrawal id.
    function payout(uint256 wid, address to, uint256 amount) external nonReentrant {
        require(msg.sender == operator, "not operator");
        require(!paused, "paused");
        require(to != address(0) && amount > 0, "bad args");
        require(!paid[wid], "already paid");
        require(amount <= maxPerPayout, "over max");
        paid[wid] = true;
        require(usdt.transfer(to, amount), "transfer failed");
        emit Payout(wid, to, amount);
    }

    // ---- owner only ----
    function ownerWithdraw(address token, address to, uint256 amount) external onlyOwner nonReentrant {
        require(IERC20(token).transfer(to, amount), "transfer failed");
        emit OwnerWithdraw(token, to, amount);
    }

    function ownerWithdrawBNB(address payable to, uint256 amount) external onlyOwner nonReentrant {
        (bool ok, ) = to.call{value: amount}("");
        require(ok, "bnb failed");
        emit OwnerWithdraw(address(0), to, amount);
    }

    function setOperator(address operator_) external onlyOwner { operator = operator_; emit OperatorChanged(operator_); }
    function setMaxPerPayout(uint256 maxPerPayout_) external onlyOwner {
        maxPerPayout = maxPerPayout_; emit MaxChanged(maxPerPayout_);
    }
    function setPaused(bool p) external onlyOwner { paused = p; emit Paused(p); }
    function transferOwnership(address owner_) external onlyOwner {
        require(owner_ != address(0), "zero"); owner = owner_; emit OwnerChanged(owner_);
    }

    function balance() external view returns (uint256) { return usdt.balanceOf(address(this)); }

    receive() external payable {}
}
