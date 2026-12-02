// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;
// Never deployed: used only as eth_call state-override code to list fights waiting to be settled.
interface IClash { function getPlayers(uint256, uint256) external view returns (address[] memory, uint256[] memory, uint256[] memory); }
contract Scan {
    function scan(address c, uint256 offset, uint256 limit) external view returns (uint256 bn, address[] memory out) {
        bn = block.number;
        (address[] memory a,,) = IClash(c).getPlayers(offset, limit);
        out = new address[](a.length);
        uint256 k;
        for (uint256 i; i < a.length; i++) {
            (bool ok, bytes memory r) = c.staticcall(abi.encodeWithSelector(0xe2eb41ff, a[i]));
            if (!ok || r.length < 512) continue;
            uint256 target; uint256 pb;
            assembly { target := mload(add(r, 480)) pb := mload(add(r, 512)) }
            if (target != 0 && pb < bn && bn - pb <= 250) out[k++] = a[i];
        }
        assembly { mstore(out, k) }
    }
}
