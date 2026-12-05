"""Enhanced WS truncation consumer tracer (depth <= 3 with cycle guard + bitwise/command-word write).

Read-only wraps a loaded `widthchain` module at runtime without modifying any legacy experiment directory.
"""
from __future__ import annotations

BITWISE_COMPOUND_OPS = frozenset({"|=", "&=", "^="})
BITWISE_SHIFT_OPS = frozenset({"|", "&", "^", "<<", ">>"})


def _is_memory_lhs(W, lhs) -> bool:
    """True when assignment LHS writes to memory/struct/array rather than a plain local variable."""
    K = W.K
    if lhs is None:
        return False
    if lhs.kind in (K.ARRAY_SUBSCRIPT_EXPR, K.MEMBER_REF_EXPR):
        return True
    if lhs.kind == K.UNARY_OPERATOR:
        toks = [t.spelling for t in lhs.get_tokens()]
        return bool(toks and toks[0] == "*")
    return False


def _compound_op_spelling(W, p) -> str:
    """Return compound assignment operator spelling (e.g. '|=', '+=') reliably across libclang versions."""
    try:
        op = W.op_of(p)
        if op:
            return op
    except Exception:  # noqa: BLE001
        pass
    ch = list(p.get_children())
    if len(ch) >= 2:
        lhs_end = ch[0].extent.end.offset
        rhs_start = ch[1].extent.start.offset
        for tok in p.get_tokens():
            if tok.extent.start.offset >= lhs_end and tok.extent.end.offset <= rhs_start:
                if tok.spelling in ("|=", "&=", "^=", "+=", "-=", "*=", "/=", "%=", "<<=", ">>="):
                    return tok.spelling
    return ""


def _join_via(head: str, tail: str | None) -> str:
    return f"{head} → {tail}" if tail else head


def install_ws_consumer(W, *, max_depth: int = 3) -> dict:
    """Patch a loaded `widthchain` module in-memory with depth<=max_depth + bitwise-write consumer rules.

    Returns a dict holding original functions so callers can inspect or restore if needed.
    """
    orig = {
        "classify": W.classify,
        "var_consumers": W.var_consumers,
        "param_consumers": W.param_consumers,
        "SEMANTIC": set(W.SEMANTIC),
        "OBSERVE": dict(W.OBSERVE),
    }

    K = W.K
    W.SEMANTIC = set(W.SEMANTIC) | {"位域写入"}
    W.OBSERVE = dict(W.OBSERVE)
    W.OBSERVE["位域写入"] = "写入硬件命令字或内存位域的高位在窄构建上丢失"

    def classify_v2(U, use, depth, visited=frozenset()):
        node = use
        bit_encoded = False
        while True:
            p = U.up(node)
            if p is None:
                return [dict(kind="断点", why="没有父节点", **U.loc(use))]
            if p.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR, K.CSTYLE_CAST_EXPR):
                node = p
                continue
            if p.kind == K.UNARY_OPERATOR:
                node = p
                continue
            if p.kind == K.BINARY_OPERATOR:
                op = W.op_of(p)
                if op in W.CMP:
                    if U.in_time_macro(p):
                        return [dict(kind="反证：合法回绕比较", text=W.text(p), **U.loc(p))]
                    return [dict(kind="比较", text=W.text(p), **U.loc(p))]
                if op in ("&&", "||"):
                    return [dict(kind="真值判断", text=W.text(p), **U.loc(p))]
                if op == "=":
                    lhs = W.strip(list(p.get_children())[0])
                    if lhs == W.strip(node) or lhs == node:
                        return [dict(kind="写入自身", **U.loc(p))]
                    if bit_encoded and _is_memory_lhs(W, lhs):
                        return [dict(kind="位域写入", text=W.text(p), **U.loc(p))]
                    return [dict(kind="断点", why=f"写入 {W.text(lhs, 40)}，未继续追", **U.loc(p))]
                if op in W.ARITH:
                    if op in BITWISE_SHIFT_OPS:
                        bit_encoded = True
                    node = p
                    continue
                return [dict(kind="断点", why=f"运算 {op}", **U.loc(p))]
            if p.kind == K.COMPOUND_ASSIGNMENT_OPERATOR:
                lhs = list(p.get_children())[0]
                if node == lhs:
                    return [dict(kind="累加", why="累加到自身", text=W.text(p), **U.loc(p))]
                cop = _compound_op_spelling(W, p)
                if cop in BITWISE_COMPOUND_OPS:
                    return [dict(kind="位域写入", text=W.text(p), **U.loc(p))]
                return [dict(kind="累加", text=W.text(p), **U.loc(p))]
            if p.kind in (K.IF_STMT, K.WHILE_STMT, K.DO_STMT, K.FOR_STMT, K.CONDITIONAL_OPERATOR):
                ch = list(p.get_children())
                idx = {K.IF_STMT: 0, K.WHILE_STMT: 0, K.DO_STMT: 1, K.CONDITIONAL_OPERATOR: 0}.get(p.kind)
                if idx is not None and idx < len(ch) and ch[idx] == node:
                    return [dict(kind="真值判断", text=W.text(p, 60), **U.loc(p))]
                if p.kind == K.CONDITIONAL_OPERATOR:
                    node = p
                    continue
                return [dict(kind="断点", why=f"语句 {p.kind.name}", **U.loc(p))]
            if p.kind == K.CALL_EXPR:
                if p.spelling == "__builtin_expect":
                    return [dict(kind="真值判断", text=W.text(p, 60), **U.loc(p))]
                args = list(p.get_arguments())
                i = next((j for j, a in enumerate(args) if a == node), None)
                if i is None:
                    return [dict(kind="断点", why="作为被调函数表达式", **U.loc(p))]
                callee = p.referenced
                d = callee.get_definition() if callee is not None else None
                has_body = d is not None and any(c.kind == K.COMPOUND_STMT for c in d.get_children())
                if has_body and depth < max_depth and d.semantic_parent is not None:
                    params = list(d.get_arguments())
                    if i < len(params):
                        try:
                            ckey = (d.canonical.hash, i)
                        except Exception:  # noqa: BLE001
                            ckey = (d.spelling, d.extent.start.line, i)
                        if ckey in visited:
                            return [dict(kind="断点", why=f"传给 {p.spelling}()（递归环停止）的第 {i} 个实参", **U.loc(p))]
                        sub = param_consumers_v2(U, d, params[i], depth + 1, visited | {ckey})
                        via = f"传给 {p.spelling}() 的形参 {params[i].spelling}"
                        return (
                            [dict(c, via=_join_via(via, c.get("via"))) for c in sub]
                            or [dict(kind="断点", why=f"{via}，形参未被使用", **U.loc(p))]
                        )
                pn = ""
                decl = callee.get_definition() or callee if callee is not None else None
                if decl is not None:
                    ps = list(decl.get_arguments())
                    pn = ps[i].spelling if i < len(ps) else ""
                if W.PNAME.search(pn or ""):
                    return [dict(kind="传出", text=f"作为 {pn} 传给 {p.spelling}()", **U.loc(p))]
                reason = "超出深度" if (has_body and depth >= max_depth) else ("超出深度" if depth else "单元外")
                return [dict(kind="断点", why=f"传给 {p.spelling}()（{reason}）的第 {i} 个实参", **U.loc(p))]
            if p.kind == K.ARRAY_SUBSCRIPT_EXPR:
                ch = list(p.get_children())
                if len(ch) > 1 and ch[1] == node:
                    return [dict(kind="下标", text=W.text(p), **U.loc(p))]
                node = p
                continue
            if p.kind == K.RETURN_STMT:
                return [dict(kind="断点", why="返回给调用方", **U.loc(p))]
            if p.kind == K.VAR_DECL:
                return [dict(kind="断点", why=f"写入 {p.spelling}，未继续追", **U.loc(p))]
            return [dict(kind="断点", why=f"上下文 {p.kind.name}", **U.loc(p))]

    def var_consumers_v2(U, fn, var, after, depth, limit=3, visited=frozenset()):
        U.index(fn)
        events = []
        for n in W.walk(fn):
            if n.kind == K.DECL_REF_EXPR and n.referenced == var and n.extent.start.offset > after:
                p = U.up(n)
                q = n
                while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
                    q, p = p, U.up(p)
                write = p is not None and p.kind == K.BINARY_OPERATOR and W.op_of(p) == "=" and list(p.get_children())[0] == q
                events.append((n.extent.start.offset, "write" if write else "use", n))
        events.sort(key=lambda x: x[0])
        out = []
        for _, ev, n in events:
            if ev == "write":
                if not out:
                    return [dict(kind="反证：重新赋值", why="第一次使用之前被重新赋值", **U.loc(n))]
                break
            out += classify_v2(U, n, depth, visited)
            if len(out) >= limit:
                break
        return out[:limit]

    def param_consumers_v2(U, d, param, depth, visited=frozenset()):
        body = [c for c in d.get_children() if c.kind == K.COMPOUND_STMT]
        if not body:
            return []
        return var_consumers_v2(U, d, param, body[0].extent.start.offset, depth, visited=visited)

    W.classify = classify_v2
    W.var_consumers = var_consumers_v2
    W.param_consumers = param_consumers_v2
    return orig
