
from ethereum.ercs import IERC20
@external
def rec(h: bytes32, v: uint256, r: bytes32, s: bytes32) -> address:
    return ecrecover(h, v, r, s)
