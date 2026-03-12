from sqlalchemy import create_engine, text
from app.config import POSTGRES_URL

engine = create_engine(POSTGRES_URL)

def lesson_exists(lesson_id):
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT 1 FROM lessons WHERE lesson_id = :id"),
            {"id": lesson_id}
        ).fetchone()
        return result is not None

def upsert_class(class_code, class_name):
    with engine.begin() as conn:
        conn.execute(text("""
        INSERT INTO classes (class_code, class_name)
        VALUES (:code, :name)
        ON CONFLICT (class_code)
        DO UPDATE SET class_name = EXCLUDED.class_name
        """), {"code": class_code, "name": class_name})


def upsert_subject(class_code, subject_code, subject_name):
    with engine.begin() as conn:
        conn.execute(text("""
        INSERT INTO subjects (class_id, subject_code, subject_name)
        VALUES (:class_id, :subject_code, :subject_name)
        ON CONFLICT (class_id, subject_code)
        DO UPDATE SET subject_name = EXCLUDED.subject_name
        """), {
            "class_id": class_code,
            "subject_code": subject_code,
            "subject_name": subject_name
        })


def upsert_topic(subject_id, topic_order, topic_name):
    with engine.begin() as conn:
        conn.execute(text("""
        INSERT INTO topics (subject_id, topic_order, topic_name)
        VALUES (:subject_id, :topic_order, :topic_name)
        ON CONFLICT (subject_id, topic_order)
        DO UPDATE SET topic_name = EXCLUDED.topic_name
        """), locals())


def upsert_lesson(topic_id, lesson_order, lesson_name, description):
    with engine.begin() as conn:
        conn.execute(text("""
        INSERT INTO lessons (topic_id, lesson_order, lesson_name, description)
        VALUES (:topic_id, :lesson_order, :lesson_name, :description)
        ON CONFLICT (topic_id, lesson_order)
        DO UPDATE SET
            lesson_name = EXCLUDED.lesson_name,
            description = EXCLUDED.description
        """), locals())
def upsert_structure(
    class_code,
    class_name,
    subject_code,
    subject_name,
    topic_order,
    topic_name,
    lesson_order,
    lesson_name,
    description=""
):
    upsert_class(class_code, class_name)
    upsert_subject(class_code, subject_code, subject_name)

    subject_id = f"{class_code}-{subject_code}"
    upsert_topic(subject_id, topic_order, topic_name)

    topic_id = f"{subject_id}-T{str(topic_order).zfill(2)}"
    upsert_lesson(topic_id, lesson_order, lesson_name, description)

#support for crud 

def update_lesson_info(lesson_id, lesson_name, description):
    with engine.begin() as conn:
        conn.execute(text("""
        UPDATE lessons
        SET lesson_name = :lesson_name,
            description = :description,
            updated_at = NOW()
        WHERE lesson_id = :lesson_id
        """), locals())


def soft_delete_lesson(lesson_id):
    with engine.begin() as conn:
        conn.execute(text("""
        UPDATE lessons
        SET is_deleted = TRUE,
            updated_at = NOW()
        WHERE lesson_id = :lesson_id
        """), {"lesson_id": lesson_id})
# support for search and filter 

from sqlalchemy import text
from sqlalchemy.orm import Session

def filter_lessons_raw(db: Session, class_id: str = None, subject_id: str = None, 
                       topic_id: str = None, start_date: str = None, end_date: str = None):
    # Khởi tạo câu lệnh SQL cơ bản
    query_str = "SELECT * FROM lessons WHERE is_deleted = FALSE"
    params = {}

    # Lọc theo Class/Subject/Topic dựa trên tiền tố của lesson_id (C10-TIN-T01...)
    if class_id:
        query_str += " AND lesson_id LIKE :class_id"
        params["class_id"] = f"{class_id}%"
    if subject_id:
        query_str += " AND lesson_id LIKE :subject_id"
        params["subject_id"] = f"{subject_id}%"
    if topic_id:
        query_str += " AND topic_id = :topic_id"
        params["topic_id"] = topic_id
    
    # Lọc theo ngày tháng
    if start_date:
        query_str += " AND created_at >= :start_date"
        params["start_date"] = start_date
    if end_date:
        query_str += " AND created_at <= :end_date"
        params["end_date"] = end_date

    query_str += " ORDER BY lesson_order ASC"
    
    result = db.execute(text(query_str), params)
    # Chuyển đổi kết quả sang list of dicts
    return [dict(row._mapping) for row in result]

from sqlalchemy import text
from app.database import SessionLocal

def get_tables():
    db = SessionLocal()
    try:
        result = db.execute(text("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name
        """))
        return [row[0] for row in result.fetchall()]
    finally:
        db.close()


def get_table_data(table_name: str):
    db = SessionLocal()
    try:
        result = db.execute(text(f'SELECT * FROM "{table_name}" LIMIT 200'))
        return [dict(row._mapping) for row in result]
    finally:
        db.close()


#them xoa sua trong postgres dashboard

#from app.database.postgres import get_pg_connection
from app.database.postgres import get_conn as get_pg_connection

ALLOWED_TABLES = {"classes", "subject", "topic", "lessons"}


def validate_table(table: str):
    if table not in ALLOWED_TABLES:
        raise ValueError("Invalid table")


def insert_record(table: str, data: dict):

    validate_table(table)

    conn = get_pg_connection()
    try:
        with conn:
            with conn.cursor() as cur:

                columns = list(data.keys())
                values = list(data.values())

                placeholders = ", ".join(["%s"] * len(values))
                cols = ", ".join(columns)

                query = f"""
                    INSERT INTO {table} ({cols})
                    VALUES ({placeholders})
                    RETURNING *
                """

                cur.execute(query, values)
                return cur.fetchone()

    finally:
        conn.close()


def update_record(table: str, record_id: str, data: dict):

    validate_table(table)

    id_field = f"{table[:-1]}_id"
    data.pop(id_field, None)

    conn = get_pg_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                fields = ", ".join([f"{k}=%s" for k in data])
                values = list(data.values())
                values.append(record_id)

                query = f"""
                    UPDATE {table}
                    SET {fields}, updated_at = NOW()
                    WHERE {id_field} = %s
                    RETURNING *
                """

                cur.execute(query, values)
                return cur.fetchone()

    finally:
        conn.close()


def soft_delete_record(table: str, record_id: str):

    validate_table(table)

    id_field = f"{table[:-1]}_id"

    conn = get_pg_connection()

    try:
        with conn:
            with conn.cursor() as cur:

                query = f"""
                    UPDATE {table}
                    SET is_deleted = TRUE,
                        updated_at = NOW()
                    WHERE {id_field} = %s
                """

                cur.execute(query, (record_id,))

    finally:
        conn.close()
'''
def insert_keywords(lesson_id, keywords):

    if not keywords:
        print("⚠️ No keywords extracted:", lesson_id)
        return

    keyword_id = lesson_id + "-K01"

    with engine.begin() as conn:

        conn.execute(text("""
        INSERT INTO keywords (keyword_id, lesson_id, keywords)
        VALUES (:keyword_id, :lesson_id, :keywords)
        ON CONFLICT (keyword_id)
        DO UPDATE SET
            keywords = EXCLUDED.keywords,
            created_at = NOW()
        """), {
            "keyword_id": keyword_id,
            "lesson_id": lesson_id,
            "keywords": keywords
        })

    print("✅ Postgres keywords saved:", keywords)
'''
def insert_keywords(lesson_id, keywords):

    if not keywords:
        print("⚠️ No keywords extracted:", lesson_id)
        return

    keyword_id = lesson_id + "-K01"

    with engine.begin() as conn:

        conn.execute(text("""
        INSERT INTO keywords (keyword_id, lesson_id, keywords)
        VALUES (:keyword_id, :lesson_id, :keywords)
        ON CONFLICT (keyword_id)
        DO UPDATE SET
            keywords = EXCLUDED.keywords,
            created_at = NOW()
        """), {
            "keyword_id": keyword_id,
            "lesson_id": lesson_id,
            "keywords": keywords
        })
def upsert_keywords(lesson_id, keywords):

    conn = get_connection()
    cursor = conn.cursor()

    # kiểm tra tồn tại
    cursor.execute(
        """
        SELECT lesson_id
        FROM keyword
        WHERE lesson_id=%s
        """,
        (lesson_id,)
    )

    exists = cursor.fetchone()

    if exists:

        # update
        cursor.execute(
            """
            UPDATE keyword
            SET keywords=%s
            WHERE lesson_id=%s
            """,
            (keywords, lesson_id)
        )

    else:

        keyword_id = f"{lesson_id}-K01"

        cursor.execute(
            """
            INSERT INTO keyword(keyword_id, lesson_id, keywords)
            VALUES(%s,%s,%s)
            """,
            (keyword_id, lesson_id, keywords)
        )

    conn.commit()

    cursor.close()
    conn.close()