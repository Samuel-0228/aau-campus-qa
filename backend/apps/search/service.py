"""Hybrid PostgreSQL search (FTS + pg_trgm + optional pgvector CPU embeddings).

Per NFR-20: if `sentence-transformers` is not installed or fails to load,
search and duplicate detection gracefully fall back to normalized keyword +
trigram similarity without crashing or reporting semantic mode falsely.
"""
import logging
import time

from django.db import connection

from .normalizer import normalize_text

logger = logging.getLogger(__name__)

EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
_MODEL_STATE = {"loaded": False, "model": None, "error": None}


def get_embedding_model():
    """Lazy-load the lightweight 384-dim multilingual CPU model if available."""
    if _MODEL_STATE["loaded"]:
        return _MODEL_STATE["model"]
    _MODEL_STATE["loaded"] = True
    try:
        from sentence_transformers import SentenceTransformer

        _MODEL_STATE["model"] = SentenceTransformer(EMBEDDING_MODEL_NAME, device="cpu")
        logger.info("Loaded embedding model: %s", EMBEDDING_MODEL_NAME)
    except Exception as exc:
        _MODEL_STATE["model"] = None
        _MODEL_STATE["error"] = str(exc)
        logger.info("Embedding model unavailable, using keyword/trigram fallback: %s", exc)
    return _MODEL_STATE["model"]


def is_semantic_available() -> bool:
    return get_embedding_model() is not None


def encode_text(text: str) -> list[float] | None:
    """Return a 384-dim normalized embedding vector, or None if model unavailable."""
    model = get_embedding_model()
    if model is None or not text.strip():
        return None
    try:
        vec = model.encode(text, normalize_embeddings=True)
        return [float(x) for x in vec.tolist()]
    except Exception as exc:
        logger.warning("Failed to compute embedding: %s", exc)
        return None


def _vector_literal(vec: list[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


def save_question_embedding(question_id: int, text: str) -> bool:
    """Store embedding vector on `question.embedding` if model is available."""
    vec = encode_text(text)
    if vec is None:
        return False
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE question SET embedding = %s::vector WHERE question_id = %s;",
            [_vector_literal(vec), question_id],
        )
    return True


def find_similar_questions(title: str, limit: int = 3, exclude_id: int | None = None) -> dict:
    """FR-17 / FRM-03: Return top similar existing questions with score & latency_ms."""
    started = time.perf_counter()
    norm = normalize_text(title, expand_aliases=True)
    if len(title.strip()) < 5:
        return {"results": [], "mode": "none", "latency_ms": 0.0}

    vec = encode_text(title)
    params: list = []
    exclude_sql = ""
    if exclude_id:
        exclude_sql = "AND q.question_id <> %s"
        params.append(exclude_id)

    rows = []
    mode = "keyword_trigram"

    with connection.cursor() as cursor:
        if vec is not None:
            vec_str = _vector_literal(vec)
            mode = "hybrid_semantic"
            # HNSW-friendly CTE: let PostgreSQL scan `idx_question_embedding` via ORDER BY <=> LIMIT k
            # instead of hiding the vector distance behind an OR condition.
            cursor.execute("SET LOCAL pg_trgm.similarity_threshold = 0.16;")
            sql = f"""
                WITH vec_cand AS (
                    SELECT q.question_id,
                           (1 - (q.embedding <=> %s::vector)) AS vec_score
                    FROM question q
                    WHERE q.status <> 'HIDDEN'
                      AND q.embedding IS NOT NULL
                      {exclude_sql}
                    ORDER BY q.embedding <=> %s::vector
                    LIMIT 25
                ),
                kw_cand AS (
                    SELECT q.question_id, 0.0::double precision AS vec_score
                    FROM question q
                    WHERE q.status <> 'HIDDEN'
                      {exclude_sql}
                      AND (
                        q.search_vector @@ plainto_tsquery('simple', %s)
                        OR q.search_text %% %s
                      )
                    ORDER BY q.date_posted DESC
                    LIMIT 25
                ),
                merged AS (
                    SELECT question_id, MAX(vec_score) AS vec_score
                    FROM (SELECT * FROM vec_cand UNION ALL SELECT * FROM kw_cand) u
                    GROUP BY question_id
                )
                SELECT
                    q.question_id,
                    q.title,
                    COALESCE(c.course_code, '') AS course_code,
                    (SELECT COUNT(*) FROM answer a WHERE a.question_id = q.question_id) AS answer_count,
                    GREATEST(
                        CASE WHEN m.vec_score >= 0.45 THEN m.vec_score ELSE 0 END,
                        COALESCE(similarity(q.search_text, %s), 0),
                        COALESCE(similarity(lower(q.title), lower(%s)), 0)
                    ) AS score
                FROM merged m
                JOIN question q ON q.question_id = m.question_id
                LEFT JOIN course c ON c.course_id = q.course_id
                WHERE m.vec_score >= 0.45
                   OR q.search_vector @@ plainto_tsquery('simple', %s)
                   OR q.search_text %% %s
                ORDER BY score DESC, q.date_posted DESC
                LIMIT %s;
            """
            cursor.execute(
                sql,
                [vec_str] + params + [vec_str] + params + [norm, norm, norm, title, norm, norm, limit],
            )
            rows = cursor.fetchall()
        else:
            # Stage 1 (NFR-02 < 50 ms at 10k rows): hit `idx_question_fts` (GIN) using OR-ed prefix terms
            # so any matching keyword returns in ~3 ms instead of scanning 10,000 rows.
            import re
            clean_tokens = []
            for raw_tok in norm.split():
                tok = re.sub(r"[^0-9a-zA-Z\u1200-\u137f]", "", raw_tok)
                if len(tok) >= 2:
                    clean_tokens.append(tok)
                if len(clean_tokens) >= 8:
                    break
            if clean_tokens:
                ts_or = " | ".join(f"{tok}:*" for tok in clean_tokens)
                if ts_or:
                    fts_sql = f"""
                        WITH cand AS (
                            SELECT q.question_id,
                                   ts_rank(q.search_vector, to_tsquery('simple', %s)) AS fts_rank
                            FROM question q
                            WHERE q.status <> 'HIDDEN'
                              {exclude_sql}
                              AND q.search_vector @@ to_tsquery('simple', %s)
                            ORDER BY fts_rank DESC, q.date_posted DESC
                            LIMIT 25
                        )
                        SELECT
                            q.question_id,
                            q.title,
                            COALESCE(c.course_code, '') AS course_code,
                            (SELECT COUNT(*) FROM answer a WHERE a.question_id = q.question_id) AS answer_count,
                            GREATEST(
                                COALESCE(similarity(q.search_text, %s), 0),
                                COALESCE(similarity(lower(q.title), lower(%s)), 0),
                                LEAST(0.85, cand.fts_rank)
                            ) AS score
                        FROM cand
                        JOIN question q ON q.question_id = cand.question_id
                        LEFT JOIN course c ON c.course_id = q.course_id
                        ORDER BY score DESC, q.date_posted DESC
                        LIMIT %s;
                    """
                    cursor.execute(fts_sql, [ts_or] + params + [ts_or, norm, title, limit])
                    rows = cursor.fetchall()

            # Stage 2 fallback: typo/fuzzy trigram check only if FTS found fewer than `limit` rows
            if len(rows) < limit:
                found_ids = [r[0] for r in rows]
                extra_exclude = exclude_sql
                trgm_params = list(params)
                if found_ids:
                    placeholders = ",".join(["%s"] * len(found_ids))
                    extra_exclude += f" AND q.question_id NOT IN ({placeholders})"
                    trgm_params.extend(found_ids)
                cursor.execute("SET LOCAL pg_trgm.similarity_threshold = 0.2;")
                trgm_sql = f"""
                    SELECT
                        q.question_id,
                        q.title,
                        COALESCE(c.course_code, '') AS course_code,
                        (SELECT COUNT(*) FROM answer a WHERE a.question_id = q.question_id) AS answer_count,
                        GREATEST(
                            COALESCE(similarity(q.search_text, %s), 0),
                            COALESCE(similarity(lower(q.title), lower(%s)), 0)
                        ) AS score
                    FROM question q
                    LEFT JOIN course c ON c.course_id = q.course_id
                    WHERE q.status <> 'HIDDEN'
                      {extra_exclude}
                      AND q.search_text %% %s
                    ORDER BY score DESC, q.date_posted DESC
                    LIMIT %s;
                """
                cursor.execute(trgm_sql, [norm, title] + trgm_params + [norm, limit - len(rows)])
                rows.extend(cursor.fetchall())

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    results = [
        {
            "question_id": r[0],
            "title": r[1],
            "course_code": r[2] or None,
            "answer_count": int(r[3]),
            "similarity": round(float(r[4]) * 100, 1),
        }
        for r in rows
    ]
    return {"results": results, "mode": mode, "latency_ms": elapsed_ms}


def search_questions_ranked(
    *,
    query: str,
    department_code: str = "",
    course_code: str = "",
    tag_name: str = "",
    status_filter: str = "all",
    limit: int = 20,
) -> dict:
    """FR-15 / FR-16 / FRM-05: Bilingual ranked search returning question IDs + scores + latency."""
    started = time.perf_counter()
    norm = normalize_text(query, expand_aliases=True)
    vec = encode_text(query) if query.strip() else None

    clauses = ["q.status <> 'HIDDEN'"]
    where_params: list = []

    if department_code:
        clauses.append("UPPER(d.department_code) = UPPER(%s)")
        where_params.append(department_code.strip())
    if course_code:
        clauses.append("UPPER(c.course_code) = UPPER(%s)")
        where_params.append(course_code.strip())
    if tag_name:
        clauses.append(
            "EXISTS (SELECT 1 FROM question_tag qt JOIN tag t ON t.tag_id = qt.tag_id "
            "WHERE qt.question_id = q.question_id AND LOWER(t.tag_name) = LOWER(%s))"
        )
        where_params.append(tag_name.strip().lstrip("#"))

    sf = (status_filter or "all").lower()
    if sf == "unanswered":
        clauses.append("NOT EXISTS (SELECT 1 FROM answer a WHERE a.question_id = q.question_id)")
    elif sf == "answered":
        clauses.append("EXISTS (SELECT 1 FROM answer a WHERE a.question_id = q.question_id)")
    elif sf == "accepted":
        clauses.append("EXISTS (SELECT 1 FROM answer a WHERE a.question_id = q.question_id AND a.is_accepted = TRUE)")
    elif sf == "verified":
        clauses.append(
            "EXISTS (SELECT 1 FROM answer a JOIN verification v ON v.answer_id = a.answer_id "
            "WHERE a.question_id = q.question_id AND v.status = 'VERIFIED')"
        )

    mode = "keyword_trigram"
    score_expr = "0.0"
    score_params: list = []

    if norm and vec is not None:
        # HNSW-friendly hybrid CTE: pull top-100 nearest vectors via `idx_question_embedding`
        # and union with FTS/trigram candidates before applying metadata filters & hybrid rank.
        mode = "hybrid_semantic"
        vec_str = _vector_literal(vec)
        where_sql = " AND ".join(clauses)
        sql = f"""
            WITH vec_cand AS (
                SELECT q.question_id, (1 - (q.embedding <=> %s::vector)) AS vec_score
                FROM question q
                WHERE q.status <> 'HIDDEN' AND q.embedding IS NOT NULL
                ORDER BY q.embedding <=> %s::vector
                LIMIT 100
            ),
            kw_cand AS (
                SELECT q.question_id, 0.0::double precision AS vec_score
                FROM question q
                WHERE q.status <> 'HIDDEN'
                  AND (q.search_vector @@ plainto_tsquery('simple', %s) OR q.search_text %% %s)
                LIMIT 100
            ),
            merged AS (
                SELECT question_id, MAX(vec_score) AS vec_score
                FROM (SELECT * FROM vec_cand UNION ALL SELECT * FROM kw_cand) u
                GROUP BY question_id
            )
            SELECT q.question_id,
                   (ts_rank(q.search_vector, plainto_tsquery('simple', %s)) * 0.45
                    + GREATEST(similarity(q.search_text, %s), similarity(lower(q.title), lower(%s))) * 0.35
                    + CASE WHEN m.vec_score >= 0.42 THEN m.vec_score * 0.55 ELSE 0 END) AS rank_score
            FROM merged m
            JOIN question q ON q.question_id = m.question_id
            JOIN department d ON d.department_id = q.department_id
            LEFT JOIN course c ON c.course_id = q.course_id
            WHERE {where_sql}
              AND (m.vec_score >= 0.42 OR q.search_vector @@ plainto_tsquery('simple', %s) OR q.search_text %% %s)
            ORDER BY rank_score DESC, q.date_posted DESC
            LIMIT %s;
        """
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL pg_trgm.similarity_threshold = 0.14;")
            cursor.execute(
                sql,
                [vec_str, vec_str, norm, norm, norm, norm, query] + where_params + [norm, norm, limit],
            )
            rows = cursor.fetchall()
    else:
        if norm:
            score_expr = (
                "(ts_rank(q.search_vector, plainto_tsquery('simple', %s)) * 0.65 "
                "+ GREATEST(similarity(q.search_text, %s), similarity(lower(q.title), lower(%s))) * 0.55)"
            )
            score_params = [norm, norm, query]
            clauses.append(
                "(q.search_vector @@ plainto_tsquery('simple', %s) "
                "OR q.search_text %% %s)"
            )
            where_params.extend([norm, norm])

        where_sql = " AND ".join(clauses)
        sql = f"""
            SELECT q.question_id, {score_expr} AS rank_score
            FROM question q
            JOIN department d ON d.department_id = q.department_id
            LEFT JOIN course c ON c.course_id = q.course_id
            WHERE {where_sql}
            ORDER BY rank_score DESC, q.date_posted DESC
            LIMIT %s;
        """
        with connection.cursor() as cursor:
            if norm:
                cursor.execute("SET LOCAL pg_trgm.similarity_threshold = 0.14;")
            cursor.execute(sql, score_params + where_params + [limit])
            rows = cursor.fetchall()

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    return {
        "ids": [r[0] for r in rows],
        "scores": {r[0]: round(float(r[1]), 4) for r in rows},
        "normalized_query": norm,
        "mode": mode,
        "latency_ms": elapsed_ms,
    }
