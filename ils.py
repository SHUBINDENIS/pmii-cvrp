"""Итерационный локальный поиск (ILS) для CVRP, своя реализация без солверов.

Схема одной итерации:
    кандидат = встряска(текущее)          # убрать группу соседних клиентов и вставить заново
    кандидат = локальный_поиск(кандидат)  # Relocate, Swap, 2-opt, 2-opt*
    если принять(кандидат): текущее = кандидат
    если кандидат допустим и лучше лучшего: лучшее = кандидат

Внутри поиска перегруз машины разрешён, но штрафуется: f = пробег + lam * перегруз.
Штраф lam подстраивается, чтобы примерно половина решений была допустимой.
Маршрутов всегда k, часть из них может быть пустой.
"""
import random


class Instance:
    def __init__(self, dist, demand, capacity, k, num_neighbours=30):
        self.n = len(dist)  # вместе с депо 0
        self.D = [list(map(int, row)) for row in dist]
        self.q = [int(x) for x in demand]
        self.Q = int(capacity)
        self.k = k
        # для каждого клиента ближайшие клиенты: ходы пробуем только с ними
        self.neigh = [[]]
        for c in range(1, self.n):
            others = sorted((self.D[c][j], j) for j in range(1, self.n) if j != c)
            self.neigh.append([j for _, j in others[:num_neighbours]])


class Solution:
    def __init__(self, inst, routes):
        self.I = inst
        self.routes = [list(r) for r in routes]
        self.route_of = [-1] * inst.n
        self.pos = [-1] * inst.n
        self.load = [0] * len(self.routes)
        for r in range(len(self.routes)):
            self.refresh(r)

    def copy(self):
        return Solution(self.I, self.routes)

    def refresh(self, r):
        q = self.I.q
        route = self.routes[r]
        for i, c in enumerate(route):
            self.route_of[c] = r
            self.pos[c] = i
        self.load[r] = sum(q[c] for c in route)

    def prev(self, c):
        i = self.pos[c]
        return self.routes[self.route_of[c]][i - 1] if i > 0 else 0

    def next(self, c):
        route = self.routes[self.route_of[c]]
        i = self.pos[c]
        return route[i + 1] if i + 1 < len(route) else 0

    def distance(self):
        D = self.I.D
        return sum(D[a][b] for r in self.routes for a, b in zip([0] + r, r + [0]))

    def excess(self):
        Q = self.I.Q
        return sum(max(0, l - Q) for l in self.load)

    def cost(self, lam):
        return self.distance() + lam * self.excess()


def over(load, Q):
    return load - Q if load > Q else 0


# ---------- начальное решение: алгоритм сбережений Кларка–Райта ----------

def savings_start(inst):
    D, q, Q, n = inst.D, inst.q, inst.Q, inst.n
    route = {c: [c] for c in range(1, n)}  # id маршрута -> клиенты
    owner = list(range(n))
    load = {c: q[c] for c in range(1, n)}
    savings = sorted(((D[0][i] + D[0][j] - D[i][j], i, j)
                      for i in range(1, n) for j in range(i + 1, n)), reverse=True)
    for s, i, j in savings:
        if s <= 0:
            break
        a, b = owner[i], owner[j]
        if a == b or load[a] + load[b] > Q:
            continue
        ra, rb = route[a], route[b]
        # соединять можно только концы маршрутов
        if ra[-1] == i and rb[0] == j:
            new = ra + rb
        elif ra[0] == i and rb[-1] == j:
            new = rb + ra
        elif ra[0] == i and rb[0] == j:
            new = ra[::-1] + rb
        elif ra[-1] == i and rb[-1] == j:
            new = ra + rb[::-1]
        else:
            continue
        route[a] = new
        load[a] += load[b]
        del route[b], load[b]
        for c in new:
            owner[c] = a
    routes = sorted(route.values(), key=lambda r: sum(q[c] for c in r), reverse=True)
    # если маршрутов больше k: распускаем самые лёгкие и вставляем клиентов в остальные
    extra = [c for r in routes[inst.k:] for c in r]
    routes = routes[:inst.k] + [[] for _ in range(inst.k - len(routes[:inst.k]))]
    S = Solution(inst, routes)
    for c in extra:
        insert_cheapest(S, c, lam=1000.0)
    return S


# ---------- вставка и встряска ----------

def insert_cheapest(S, c, lam):
    D, q, Q = S.I.D, S.I.q, S.I.Q
    best = None
    for r, route in enumerate(S.routes):
        pen = lam * (over(S.load[r] + q[c], Q) - over(S.load[r], Q))
        prev = 0
        for i in range(len(route) + 1):
            nxt = route[i] if i < len(route) else 0
            delta = D[prev][c] + D[c][nxt] - D[prev][nxt] + pen
            if best is None or delta < best[0]:
                best = (delta, r, i)
            prev = nxt
    _, r, i = best
    S.routes[r].insert(i, c)
    S.refresh(r)


def perturb(S, rng, lam, size):
    """Убираем клиента и его ближайших соседей, затем вставляем их по одному в лучшее место."""
    seed = rng.randrange(1, S.I.n)
    removed = [seed] + [v for v in S.I.neigh[seed] if rng.random() < 0.7][:size - 1]
    touched = set()
    for c in removed:
        r = S.route_of[c]
        S.routes[r].remove(c)
        touched.add(r)
    for r in touched:
        S.refresh(r)
    rng.shuffle(removed)
    for c in removed:
        insert_cheapest(S, c, lam)
    return removed


# ---------- локальный поиск ----------

def try_moves(S, u, lam):
    """Ищем первый улучшающий ход для клиента u. Возвращаем изменённые маршруты или None."""
    I = S.I
    D, q, Q = I.D, I.q, I.Q
    ru = S.route_of[u]
    pu, nu = S.prev(u), S.next(u)
    remove_gain = D[pu][u] + D[u][nu] - D[pu][nu]
    for v in I.neigh[u]:
        rv = S.route_of[v]
        pv, nv = S.prev(v), S.next(v)
        if ru != rv:
            pen_old = lam * (over(S.load[ru], Q) + over(S.load[rv], Q))
            # Relocate: переносим u в маршрут v, сразу после v или перед v
            pen = lam * (over(S.load[ru] - q[u], Q) + over(S.load[rv] + q[u], Q)) - pen_old
            for a, b in ((v, nv), (pv, v)):
                if D[a][u] + D[u][b] - D[a][b] - remove_gain + pen < -1e-9:
                    S.routes[ru].remove(u)
                    S.routes[rv].insert(S.pos[v] + (1 if a == v else 0), u)
                    return ru, rv
            # Swap: меняем u и v местами
            pen = lam * (over(S.load[ru] - q[u] + q[v], Q) + over(S.load[rv] - q[v] + q[u], Q)) - pen_old
            delta = (D[pu][v] + D[v][nu] + D[pv][u] + D[u][nv]
                     - D[pu][u] - D[u][nu] - D[pv][v] - D[v][nv])
            if delta + pen < -1e-9:
                S.routes[ru][S.pos[u]], S.routes[rv][S.pos[v]] = v, u
                return ru, rv
            # 2-opt*: обмен хвостами двух маршрутов после u и после v
            r1, r2, i, j = S.routes[ru], S.routes[rv], S.pos[u], S.pos[v]
            head1 = sum(q[c] for c in r1[:i + 1])
            head2 = sum(q[c] for c in r2[:j + 1])
            tail1, tail2 = S.load[ru] - head1, S.load[rv] - head2
            # вариант 1: u -> хвост v, v -> хвост u
            pen = lam * (over(head1 + tail2, Q) + over(head2 + tail1, Q)) - pen_old
            delta = D[u][nv] + D[v][nu] - D[u][nu] - D[v][nv]
            if delta + pen < -1e-9:
                S.routes[ru], S.routes[rv] = r1[:i + 1] + r2[j + 1:], r2[:j + 1] + r1[i + 1:]
                return ru, rv
            # вариант 2: u соединяется с v (начало r2 разворачивается), хвосты тоже
            pen = lam * (over(head1 + head2, Q) + over(tail1 + tail2, Q)) - pen_old
            delta = D[u][v] + D[nu][nv] - D[u][nu] - D[v][nv]
            if delta + pen < -1e-9:
                S.routes[ru], S.routes[rv] = r1[:i + 1] + r2[:j + 1][::-1], r1[i + 1:][::-1] + r2[j + 1:]
                return ru, rv
        else:
            route = S.routes[ru]
            # Relocate внутри маршрута
            for a, b in ((v, nv), (pv, v)):
                if a == u or b == u:
                    continue
                if D[a][u] + D[u][b] - D[a][b] - remove_gain < -1e-9:
                    route.remove(u)
                    k = route.index(v) if v else -1
                    route.insert(k + 1 if a == v else k, u)
                    return (ru,)
            # Swap внутри маршрута (не соседние)
            if v != nu and v != pu:
                delta = (D[pu][v] + D[v][nu] + D[pv][u] + D[u][nv]
                         - D[pu][u] - D[u][nu] - D[pv][v] - D[v][nv])
                if delta < -1e-9:
                    route[S.pos[u]], route[S.pos[v]] = v, u
                    return (ru,)
            # 2-opt: разворот участка маршрута между u и v
            i, j = S.pos[u], S.pos[v]
            if i < j:
                a, b, na, nb = u, v, nu, nv
            else:
                i, j = j, i
                a, b, na, nb = v, u, nv, nu
            if j > i + 1 and D[a][b] + D[na][nb] - D[a][na] - D[b][nb] < -1e-9:
                route[i + 1:j + 1] = route[i + 1:j + 1][::-1]
                return (ru,)
    # перенос в пустой маршрут
    for r, route in enumerate(S.routes):
        if not route and r != ru:
            pen = lam * (over(S.load[ru] - q[u], Q) - over(S.load[ru], Q))
            if D[0][u] + D[u][0] - remove_gain + pen < -1e-9:
                S.routes[ru].remove(u)
                route.append(u)
                return ru, r
            break
    return None


def local_search(S, lam, rng, start=None):
    queue = list(range(1, S.I.n)) if start is None else list(start)
    rng.shuffle(queue)
    waiting = set(queue)
    while queue:
        u = queue.pop()
        waiting.discard(u)
        changed = try_moves(S, u, lam)
        if changed:
            for r in changed:
                S.refresh(r)
                for c in S.routes[r]:
                    if c not in waiting:
                        waiting.add(c)
                        queue.append(c)


# ---------- ровно k маршрутов ----------

def split_to_k(inst, routes):
    """Если непустых маршрутов меньше k, режем маршрут по ребру (a, b) с минимальной добавкой
    d(a, 0) + d(0, b) - d(a, b). Клиенты те же, загрузка не растёт, поэтому решение остаётся допустимым."""
    D = inst.D
    routes = [list(r) for r in routes if r]
    extra = 0
    while len(routes) < inst.k:
        delta, m, h = min((D[a][0] + D[0][b] - D[a][b], m, h)
                          for m, t in enumerate(routes) for h, (a, b) in enumerate(zip(t, t[1:]), 1))
        t = routes.pop(m)
        routes += [t[:h], t[h:]]
        extra += delta
    return routes, extra


# ---------- основной цикл ----------

def ils(inst, checkpoints, seed, history=100):
    """Генератор: в каждой контрольной точке отдаёт (итерация, лучший пробег, маршруты).
    Останавливается после последней контрольной точки (критерий остановки - число итераций)."""
    iterations = max(checkpoints)
    rng = random.Random(seed)
    lam = 10.0
    cur = savings_start(inst)
    local_search(cur, lam, rng)
    best_cost, best_routes = float('inf'), None

    def consider(S):
        nonlocal best_cost, best_routes
        if S.excess() == 0:
            d = S.distance()
            if d < best_cost:
                routes, extra = split_to_k(inst, S.routes)
                if d + extra < best_cost:
                    best_cost, best_routes = d + extra, routes

    consider(cur)
    cur_f = cur.cost(lam)
    hist = [cur_f] * history  # late acceptance: сравниваем с решением history итераций назад
    max_size = max(3, min(15, inst.n // 8))
    feasible_count = 0
    marks = sorted(checkpoints)
    for it in range(1, iterations + 1):
        cand = cur.copy()
        removed = perturb(cand, rng, lam, rng.randint(2, max_size))
        start = set(removed)
        for c in removed:
            start.update(inst.neigh[c][:10])
        local_search(cand, lam, rng, start)
        consider(cand)
        feasible_count += cand.excess() == 0
        f = cand.cost(lam)
        slot = it % history
        if f <= cur_f or f <= hist[slot]:
            cur, cur_f = cand, f
        if cur_f < hist[slot]:
            hist[slot] = cur_f
        if it % 100 == 0:  # подстройка штрафа
            share = feasible_count / 100
            lam = min(1e4, lam * 1.3) if share < 0.4 else max(0.1, lam * 0.85) if share > 0.6 else lam
            feasible_count = 0
            cur_f = cur.cost(lam)
            hist = [h if h < cur_f else cur_f for h in hist]
        if it == marks[0]:
            marks.pop(0)
            yield it, best_cost, best_routes
