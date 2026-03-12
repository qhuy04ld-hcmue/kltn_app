from neo4j import GraphDatabase
from sqlalchemy import text

from app.database import SessionLocal
from app.services.embedding_service import embed_text
from app.services.mongo_service import get_lesson_files
from app.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD


driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USER, NEO4J_PASSWORD)
)


def normalize_query(q: str) -> str:
    return q.lower().strip()


def search_by_vector(query: str, limit: int = 20):

    db = SessionLocal()

    try:

        query = query.lower().strip()
        vector = embed_text(query)

        cypher = """
        CALL {

            CALL db.index.vector.queryNodes(
                'keyword_vector_index',
                60,
                $vector
            )
            YIELD node, score
            WHERE score >= 0.80
            RETURN node AS node, score AS score

            UNION

            MATCH (k:Keyword)
            WHERE toLower(k.keyword) CONTAINS toLower($query)
            RETURN k AS node, 1.0 AS score

        }

        WITH node, score

        MATCH (l:Lesson)-[:HAS_KEYWORD]->(node)

        WITH
            l.id AS lesson_id,
            count(node) AS matched_keywords,
            max(score) AS max_score,
            avg(score) AS avg_score

        WITH
            lesson_id,
            matched_keywords,
            (max_score * 0.7 + avg_score * 0.2 + matched_keywords * 0.1) AS final_score

        RETURN
            lesson_id,
            matched_keywords,
            final_score

        ORDER BY final_score DESC
        LIMIT $limit
        """

        with driver.session() as session:

            result = session.run(
                cypher,
                {
                    "vector": vector,
                    "query": query,
                    "limit": limit
                }
            )

            lessons = [record.data() for record in result]

        if not lessons:
            return []

        lesson_ids = [l["lesson_id"] for l in lessons]

        sql = text("""
        SELECT lesson_id, lesson_name, topic_id
        FROM lessons
        WHERE lesson_id = ANY(:ids)
        """)

        rows = db.execute(sql, {"ids": lesson_ids})

        lesson_map = {
            row.lesson_id: {
                "lesson_id": row.lesson_id,
                "lesson_name": row.lesson_name,
                "topic_id": row.topic_id
            }
            for row in rows
        }

        final = []

        for item in lessons:

            lesson_id = item["lesson_id"]

            if lesson_id not in lesson_map:
                continue

            lesson = lesson_map[lesson_id]

            lesson["score"] = float(item["final_score"])
            lesson["matched_keywords"] = item["matched_keywords"]
            lesson["files"] = get_lesson_files(lesson_id)

            final.append(lesson)

        return final

    finally:
        db.close()
    
'''
from sqlalchemy import text
from ..database import SessionLocal
from neo4j import GraphDatabase
from app.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
from app.services.mongo_service import get_lesson_files
from app.services.embedding_service import create_embedding

from sqlalchemy import text
from app.database import SessionLocal
from app.services.embedding_service import create_embedding
from app.services.mongo_service import get_lesson_files


from sqlalchemy import text
from app.database import SessionLocal
from app.services.embedding_service import create_embedding
from app.services.mongo_service import get_lesson_files


def search_by_vector(keyword: str, limit: int = 20):

    embedding = create_embedding(keyword)

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )

    query = """
    CALL db.index.vector.queryNodes(
        'keyword_embedding_index',
        $limit,
        $embedding
    )
    YIELD node, score

    MATCH (l:Lesson)-[:HAS_KEYWORD]->(node)
    MATCH (t:Topic)-[:HAS_LESSON]->(l)
    MATCH (s:Subject)-[:HAS_TOPIC]->(t)
    MATCH (c:Class)-[:HAS_SUBJECT]->(s)

    RETURN
        l.id AS lesson_id,
        t.id AS topic_id,
        s.id AS subject_id,
        c.id AS class_id,
        score
    ORDER BY score DESC
    """

    with driver.session() as session:
        result = session.run(query, {
            "embedding": embedding,
            "limit": limit
        })

        lessons = [record.data() for record in result]

    # ===== Lấy lesson_name từ Postgres =====

    db = SessionLocal()

    try:

        for lesson in lessons:

            r = db.execute(text("""
                SELECT lesson_name
                FROM lessons
                WHERE lesson_id = :id
            """), {"id": lesson["lesson_id"]}).fetchone()

            lesson["lesson_name"] = r[0] if r else lesson["lesson_id"]

            # file từ Mongo
            lesson["files"] = get_lesson_files(lesson["lesson_id"])

    finally:
        db.close()

    return lessons
def search_by_keyword(keyword: str, limit: int = 20, offset: int = 0):
    db = SessionLocal()
    try:
        result = db.execute(text("""
            SELECT DISTINCT l.lesson_id,
                            l.lesson_name,
                            t.topic_id,
                            s.subject_id,
                            c.class_id,
                            l.created_at
            FROM lessons l
            JOIN topics t ON l.topic_id = t.topic_id
            JOIN subjects s ON t.subject_id = s.subject_id
            JOIN classes c ON s.class_id = c.class_id
            LEFT JOIN chunks ch ON ch.lesson_id = l.lesson_id
            LEFT JOIN lesson_keywords lk ON lk.lesson_id = l.lesson_id
            LEFT JOIN keywords k ON k.keyword_id = lk.keyword_id
            WHERE l.is_deleted = FALSE AND (
                l.lesson_name ILIKE :kw
                OR l.description ILIKE :kw
                OR ch.content ILIKE :kw
                OR k.keyword_name ILIKE :kw
            )
            ORDER BY l.created_at DESC
            LIMIT :limit OFFSET :offset
        """), {
            "kw": f"%{keyword}%",
            "limit": limit,
            "offset": offset
        })

        lessons = [dict(row._mapping) for row in result]

        # Gắn file từ Mongo
        for lesson in lessons:
            lesson["files"] = get_lesson_files(lesson["lesson_id"])

        return lessons

    finally:
        db.close()


def search_by_graph(class_id=None, subject_id=None, topic_id=None):
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    query = """
    MATCH (c:Class)-[:HAS_SUBJECT]->(s:Subject)
          -[:HAS_TOPIC]->(t:Topic)
          -[:HAS_LESSON]->(l:Lesson)
    WHERE
        ($class_id IS NULL OR c.id = $class_id) AND
        ($subject_id IS NULL OR s.id = $subject_id) AND
        ($topic_id IS NULL OR t.id = $topic_id)
    RETURN l.id AS lesson_id,
           l.name AS lesson_name,
           t.id AS topic_id,
           s.id AS subject_id,
           c.id AS class_id
    """

    with driver.session() as session:
        result = session.run(query, {
            "class_id": class_id,
            "subject_id": subject_id,
            "topic_id": topic_id
        })

        lessons = [record.data() for record in result]

        for lesson in lessons:
            lesson["files"] = get_lesson_files(lesson["lesson_id"])

        return lessons
'''


'''
from sqlalchemy import text
from ..database import SessionLocal
from neo4j import GraphDatabase
from app.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD # Nên dùng từ config

def search_by_keyword(keyword: str, limit: int = 20, offset: int = 0):
    db = SessionLocal()
    try:
        # Đã đổi lesson_title -> lesson_name
        result = db.execute(text("""
            SELECT DISTINCT l.lesson_id,
                            l.lesson_name,
                            t.topic_id,
                            s.subject_id,
                            c.class_id,
                            l.created_at
            FROM lessons l
            JOIN topics t ON l.topic_id = t.topic_id
            JOIN subjects s ON t.subject_id = s.subject_id
            JOIN classes c ON s.class_id = c.class_id
            LEFT JOIN chunks ch ON ch.lesson_id = l.lesson_id
            LEFT JOIN lesson_keywords lk ON lk.lesson_id = l.lesson_id
            LEFT JOIN keywords k ON k.keyword_id = lk.keyword_id
            WHERE l.is_deleted = FALSE AND (
                l.lesson_name ILIKE :kw
                OR l.description ILIKE :kw
                OR ch.content ILIKE :kw
                OR k.keyword_name ILIKE :kw
            )
            ORDER BY l.created_at DESC
            LIMIT :limit OFFSET :offset
        """), {
            "kw": f"%{keyword}%",
            "limit": limit,
            "offset": offset
        })
        return [dict(row._mapping) for row in result]
    finally:
        db.close()

def search_by_graph(class_id=None, subject_id=None, topic_id=None):
    # Sử dụng thông tin từ config thay vì viết cứng
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    query = """
    MATCH (c:Class)-[:HAS_SUBJECT]->(s:Subject)
          -[:HAS_TOPIC]->(t:Topic)
          -[:HAS_LESSON]->(l:Lesson)
    WHERE
        ($class_id IS NULL OR c.id = $class_id) AND
        ($subject_id IS NULL OR s.id = $subject_id) AND
        ($topic_id IS NULL OR t.id = $topic_id)
    RETURN l.id AS lesson_id,
           l.name AS lesson_name,
           t.id AS topic_id,
           s.id AS subject_id,
           c.id AS class_id
    """

    with driver.session() as session:
        result = session.run(query, {
            "class_id": class_id,
            "subject_id": subject_id,
            "topic_id": topic_id
        })
        return [record.data() for record in result]
'''