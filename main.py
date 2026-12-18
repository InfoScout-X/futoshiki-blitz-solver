# Futoshiki Blitz — fastest inequality grid solver, Python 3.13.
# Bitmask domains with constraint propagation (singleton elimination,
# hidden singles, inequality arc consistency, chain bounds from the
# inequality DAG) plus minimum-remaining-values search.
import os
import sys

sys.setrecursionlimit(10000)


class Solver:
    def __init__(self, n, grid, ineqs):
        self.n = n
        self.full = (1 << n) - 1
        m = n * n
        # Peers and units (rows and columns).
        self.peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + cc for cc in range(n) if cc != c]
                ps += [rr * n + c for rr in range(n) if rr != r]
                self.peers.append(ps)
        self.units = [[r * n + c for c in range(n)] for r in range(n)]
        self.units += [[r * n + c for r in range(n)] for c in range(n)]
        # Inequality neighbours: smaller[x] < x < larger[x].
        self.smaller = [[] for _ in range(m)]
        self.larger = [[] for _ in range(m)]
        for a, b in ineqs:
            self.larger[a].append(b)
            self.smaller[b].append(a)
        # Chain bounds: a cell at the end of a chain of k smaller
        # cells is at least k+1; symmetrically for larger cells.
        lo = [1] * m
        hi = [n] * m
        for _ in range(m):
            moved = False
            for a, b in ineqs:
                if lo[b] < lo[a] + 1:
                    lo[b] = lo[a] + 1
                    moved = True
                if hi[a] > hi[b] - 1:
                    hi[a] = hi[b] - 1
                    moved = True
            if not moved:
                break
        self.dom0 = []
        for i, v in enumerate(grid):
            if v:
                self.dom0.append(1 << (v - 1))
            else:
                mask = 0
                for v in range(lo[i], hi[i] + 1):
                    mask |= 1 << (v - 1)
                self.dom0.append(mask)

    def propagate(self, dom, stack):
        n = self.n
        full = self.full
        peers = self.peers
        smaller = self.smaller
        larger = self.larger
        inq = bytearray(n * n)
        for x in stack:
            inq[x] = 1
        while True:
            while stack:
                x = stack.pop()
                inq[x] = 0
                d = dom[x]
                if d == 0:
                    return False
                if d & (d - 1) == 0:  # singleton: clear peers
                    for p in peers[x]:
                        if dom[p] & d and dom[p] != d:
                            dom[p] &= ~d
                            if dom[p] == 0:
                                return False
                            if not inq[p]:
                                inq[p] = 1
                                stack.append(p)
                # x < b  =>  b above min(x);  a < x  =>  a below max(x)
                low_bit = (d & -d).bit_length()  # min value of x
                above = full & ~((1 << low_bit) - 1)
                for b in larger[x]:
                    nd = dom[b] & above
                    if nd != dom[b]:
                        if nd == 0:
                            return False
                        dom[b] = nd
                        if not inq[b]:
                            inq[b] = 1
                            stack.append(b)
                high_bit = d.bit_length()  # max value of x
                below = (1 << (high_bit - 1)) - 1
                for a in smaller[x]:
                    nd = dom[a] & below
                    if nd != dom[a]:
                        if nd == 0:
                            return False
                        dom[a] = nd
                        if not inq[a]:
                            inq[a] = 1
                            stack.append(a)
            # Hidden singles in every row and column.
            changed = False
            for unit in self.units:
                once = 0
                twice = 0
                for x in unit:
                    d = dom[x]
                    twice |= once & d
                    once |= d
                if once != full:
                    return False
                hidden = once & ~twice
                while hidden:
                    bit = hidden & -hidden
                    hidden ^= bit
                    for x in unit:
                        if dom[x] & bit:
                            if dom[x] != bit:
                                dom[x] = bit
                                changed = True
                                if not inq[x]:
                                    inq[x] = 1
                                    stack.append(x)
                            break
            if not changed:
                return True

    def search(self, dom):
        # Minimum-remaining-values cell.
        best = -1
        best_count = 99
        for i, d in enumerate(dom):
            c = d.bit_count()
            if 1 < c < best_count:
                best_count = c
                best = i
                if c == 2:
                    break
        if best < 0:
            return dom
        d = dom[best]
        while d:
            bit = d & -d
            d ^= bit
            child = dom[:]
            child[best] = bit
            if self.propagate(child, [best]):
                solved = self.search(child)
                if solved is not None:
                    return solved
        return None

    def solve(self):
        dom = self.dom0[:]
        if not self.propagate(dom, list(range(self.n * self.n))):
            return dom
        return self.search(dom)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    data = None
    out_path = None
    try:
        for name in os.listdir(in_dir):
            if name.endswith(".in"):
                with open(os.path.join(in_dir, name), "rb") as f:
                    data = f.read()
                out_path = os.path.join(out_dir, name[:-3] + ".out")
                break
    except OSError:
        pass
    if data is None:
        data = sys.stdin.buffer.read()

    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    lines = []
    for _ in range(t):
        n, k = nums[pos], nums[pos + 1]
        pos += 2
        grid = nums[pos:pos + n * n]
        pos += n * n
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        dom = Solver(n, grid, ineqs).solve()
        for r in range(n):
            lines.append(" ".join(
                str(dom[r * n + c].bit_length()) for c in range(n)))
    text = "\n".join(lines) + "\n"
    if out_path:
        with open(out_path, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
