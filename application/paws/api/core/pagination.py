def paginate(request, qs, to_json, default_limit=25, max_limit=100):
    """Same envelope everywhere: results, total, offset, limit, next_offset (null on the last page)."""
    def num(name, default, lo, hi):
        try: return min(hi, max(lo, int(request.query_params.get(name, default))))
        except (TypeError, ValueError): return default
    limit, offset = num("limit", default_limit, 1, max_limit), num("offset", 0, 0, 10**9)
    total = len(qs) if isinstance(qs, (list, tuple)) else qs.count(); rows = list(qs[offset:offset + limit])
    return {"results": [to_json(r) for r in rows], "total": total, "offset": offset, "limit": limit, "next_offset": offset + limit if offset + limit < total else None}
