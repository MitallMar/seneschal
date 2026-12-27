from math import sqrt


def spans(points, on):
    result = []
    n = len(points)
    p = 0
    while p < n:
        if on[p]:
            a = p
            while p < n and on[p]:
                p = p + 1
            b = p - 1
            best_sq = -1.0
            best_i = a
            best_j = a
            for i in range(a, b + 1):
                xi = points[i][0]
                yi = points[i][1]
                for j in range(i, b + 1):
                    dx = xi - points[j][0]
                    dy = yi - points[j][1]
                    sq = dx * dx + dy * dy
                    if sq > best_sq:
                        best_sq = sq
                        best_i = i
                        best_j = j
            peak_z = abs(points[a][2])
            peak_index = a
            for i in range(a + 1, b + 1):
                z = abs(points[i][2])
                if z > peak_z:
                    peak_z = z
                    peak_index = i
            d = sqrt(best_sq) * 1000.0
            h = peak_z * 1000.0
            result.append([a, b, d, best_i, best_j, h, peak_index])
        else:
            p = p + 1
    return result
