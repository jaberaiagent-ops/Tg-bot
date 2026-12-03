// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

/*
  Agent Clash — AGC Card Market
  - Buy and sell AGC Cards (0x04a1…aa9f) for AGC.
  - Non-custodial: a listed card stays in the seller's wallet until it is bought.
  - Fee: 5% of every sale goes to the Agent Clash game contract. Seller gets 95%.
  - Minimum price: 10,000 AGC.
  - No owner, no admin, no pause, no upgrade. Fee and minimum are fixed forever.
*/

interface IERC20Min {
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
}

interface ICards {
    function ownerOf(uint256 id) external view returns (address);
    function getApproved(uint256 id) external view returns (address);
    function isApprovedForAll(address owner, address operator) external view returns (bool);
    function transferFrom(address from, address to, uint256 id) external;
}

contract CardMarket {
    IERC20Min public constant AGC = IERC20Min(0x63dea5aCdbE1F27c968907D08610A5f0A0284bA6);
    ICards public constant CARDS = ICards(0x04a11D1D9Dbaf0D7639AdDFF847E58088c88aa9f);
    address public constant AGENT_CLASH = 0xB031130BC7799CBF17dC4F7e79E3D278e0984105;

    uint256 public constant FEE_BPS = 500;            // 5%
    uint256 public constant MIN_PRICE = 10_000 ether; // 10,000 AGC (18 decimals)

    struct Listing { address seller; uint128 price; uint64 listedAt; }
    struct Sale { uint64 id; uint64 at; uint128 price; address seller; address buyer; }

    mapping(uint256 => Listing) public listing;
    uint256[] private _ids;                      // listed card ids
    mapping(uint256 => uint256) private _pos;    // id => index in _ids + 1
    Sale[] private _sales;

    uint256 public volume;   // total AGC traded
    uint256 public feesPaid; // total AGC sent to Agent Clash
    bool private _locked;

    event Listed(uint256 indexed id, address indexed seller, uint256 price);
    event Cancelled(uint256 indexed id, address indexed seller);
    event Sold(uint256 indexed id, address indexed seller, address indexed buyer, uint256 price, uint256 fee);

    error BadPrice();
    error NotOwner();
    error NotApproved();
    error NotListed();
    error NotSeller();
    error PriceAboveMax();
    error StaleListing();
    error SelfBuy();
    error TransferFailed();
    error Reentrancy();

    modifier nonReentrant() {
        if (_locked) revert Reentrancy();
        _locked = true;
        _;
        _locked = false;
    }

    /// List (or re-price) your card. Approve this market for the card first.
    function list(uint256 id, uint256 price) external {
        if (price < MIN_PRICE || price > type(uint128).max) revert BadPrice();
        if (CARDS.ownerOf(id) != msg.sender) revert NotOwner();
        if (CARDS.getApproved(id) != address(this) && !CARDS.isApprovedForAll(msg.sender, address(this))) revert NotApproved();
        if (_pos[id] == 0) { _ids.push(id); _pos[id] = _ids.length; }
        listing[id] = Listing(msg.sender, uint128(price), uint64(block.timestamp));
        emit Listed(id, msg.sender, price);
    }

    /// Remove a listing. The seller can always cancel; anyone can clear a listing
    /// whose seller no longer owns the card.
    function cancel(uint256 id) external {
        address seller = listing[id].seller;
        if (seller == address(0)) revert NotListed();
        if (msg.sender != seller && CARDS.ownerOf(id) == seller) revert NotSeller();
        _remove(id);
        emit Cancelled(id, seller);
    }

    /// Buy a listed card. Approve this market for `price` AGC first.
    /// `maxPrice` protects the buyer if the seller raises the price.
    function buy(uint256 id, uint256 maxPrice) external nonReentrant {
        Listing memory l = listing[id];
        if (l.seller == address(0)) revert NotListed();
        if (l.price > maxPrice) revert PriceAboveMax();
        if (msg.sender == l.seller) revert SelfBuy();
        if (CARDS.ownerOf(id) != l.seller) revert StaleListing();
        _remove(id);

        uint256 price = l.price;
        uint256 fee = price * FEE_BPS / 10_000;
        _pull(msg.sender, l.seller, price - fee);
        _pull(msg.sender, AGENT_CLASH, fee);
        CARDS.transferFrom(l.seller, msg.sender, id);

        volume += price;
        feesPaid += fee;
        _sales.push(Sale(uint64(id), uint64(block.timestamp), uint128(price), l.seller, msg.sender));
        emit Sold(id, l.seller, msg.sender, price, fee);
    }

    // ------------------------------------------------------------------ views
    function activeCount() external view returns (uint256) { return _ids.length; }
    function salesCount() external view returns (uint256) { return _sales.length; }

    /// Listings from `start`, up to `n`. `live` is false when the seller no longer
    /// owns the card or the market is no longer approved for it.
    function active(uint256 start, uint256 n) external view
        returns (uint256[] memory ids, Listing[] memory ls, bool[] memory live)
    {
        uint256 len = _ids.length;
        if (start > len) start = len;
        if (n > len - start) n = len - start;
        ids = new uint256[](n); ls = new Listing[](n); live = new bool[](n);
        for (uint256 k; k < n; k++) {
            uint256 id = _ids[start + k];
            Listing memory l = listing[id];
            ids[k] = id; ls[k] = l;
            live[k] = _owner(id) == l.seller &&
                (CARDS.getApproved(id) == address(this) || CARDS.isApprovedForAll(l.seller, address(this)));
        }
    }

    /// Latest sales first, up to `n`.
    function recentSales(uint256 n) external view returns (Sale[] memory list_) {
        uint256 len = _sales.length;
        if (n > len) n = len;
        list_ = new Sale[](n);
        for (uint256 k; k < n; k++) list_[k] = _sales[len - 1 - k];
    }

    // --------------------------------------------------------------- internal
    function _owner(uint256 id) internal view returns (address o) {
        try CARDS.ownerOf(id) returns (address a) { o = a; } catch {}
    }

    function _remove(uint256 id) internal {
        uint256 p = _pos[id];
        if (p != 0) {
            uint256 last = _ids[_ids.length - 1];
            _ids[p - 1] = last;
            _pos[last] = p;
            _ids.pop();
            delete _pos[id];
        }
        delete listing[id];
    }

    function _pull(address from, address to, uint256 amount) internal {
        (bool ok, bytes memory r) = address(AGC).call(abi.encodeCall(IERC20Min.transferFrom, (from, to, amount)));
        if (!ok || (r.length != 0 && !abi.decode(r, (bool)))) revert TransferFailed();
    }
}
