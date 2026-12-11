import math

R = 6371008.8


def hav(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


class Grid:
    """Tiny spatial hash for nearest-point queries (cell ~ 0.01 deg)."""

    def __init__(self, cell=0.01):
        self.cell = cell
        self.b = {}

    def _k(self, lat, lon):
        return int(lat / self.cell), int(lon / self.cell)

    def add(self, key, lat, lon):
        self.b.setdefault(self._k(lat, lon), []).append((key, lat, lon))

    def nearest(self, lat, lon, max_m=5000):
        ci, cj = self._k(lat, lon)
        best = None
        for ring in range(0, 6):
            for i in range(ci - ring, ci + ring + 1):
                for j in range(cj - ring, cj + ring + 1):
                    if max(abs(i - ci), abs(j - cj)) != ring:
                        continue
                    for key, la, lo in self.b.get((i, j), ()):
                        d = hav(lat, lon, la, lo)
                        if best is None or d < best[1]:
                            best = (key, d)
            if best is not None and best[1] <= ring * self.cell * 100000:
                break
        if best and best[1] <= max_m:
            return best
        return None

    def within(self, lat, lon, radius_m):
        out = []
        n = int(radius_m / (self.cell * 111000)) + 1
        ci, cj = self._k(lat, lon)
        for i in range(ci - n, ci + n + 1):
            for j in range(cj - n, cj + n + 1):
                for key, la, lo in self.b.get((i, j), ()):
                    d = hav(lat, lon, la, lo)
                    if d <= radius_m:
                        out.append((key, d))
        return out
