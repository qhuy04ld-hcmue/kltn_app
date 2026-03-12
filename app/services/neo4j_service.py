from neo4j import GraphDatabase
from app.config import *

driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USER, NEO4J_PASSWORD)
)


def sync_graph(class_code, subject_code, topic_order, lesson_order):
    topic_code = f"T{str(topic_order).zfill(2)}"
    lesson_code = f"L{str(lesson_order).zfill(2)}"

    subject_id = f"{class_code}-{subject_code}"
    topic_id = f"{subject_id}-{topic_code}"
    lesson_id = f"{topic_id}-{lesson_code}"

    with driver.session() as session:
        session.run("""
        MERGE (thing:Thing {id:'THING'})

        MERGE (c:Class {id:$class})
        MERGE (s:Subject {id:$subject})
        MERGE (t:Topic {id:$topic})
        MERGE (l:Lesson {id:$lesson})

        MERGE (thing)-[:HAS_CLASS]->(c)
        MERGE (c)-[:HAS_SUBJECT]->(s)
        MERGE (s)-[:HAS_TOPIC]->(t)
        MERGE (t)-[:HAS_LESSON]->(l)
        """, {
            "class": class_code,
            "subject": subject_id,
            "topic": topic_id,
            "lesson": lesson_id
        })
#support for crud
def update_lesson_topic(lesson_id, new_topic_id):
    with driver.session() as session:
        session.run("""
        MATCH (l:Lesson {id:$lesson_id})-[r:HAS_TOPIC]->()
        DELETE r
        """, {"lesson_id": lesson_id})

        session.run("""
        MATCH (t:Topic {id:$topic_id}),
              (l:Lesson {id:$lesson_id})
        MERGE (t)-[:HAS_LESSON]->(l)
        """, {
            "lesson_id": lesson_id,
            "topic_id": new_topic_id
        })


def soft_delete_lesson(lesson_id):
    with driver.session() as session:
        session.run("""
        MATCH (l:Lesson {id:$lesson_id})
        SET l.is_deleted = true
        """, {"lesson_id": lesson_id})

from neo4j import GraphDatabase
from app.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD


driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USER, NEO4J_PASSWORD)
)


def get_graph():
    """
    Trả về danh sách node và relationship
    cho admin dashboard hiển thị graph.
    """

    with driver.session() as session:

        # Lấy node
        nodes_result = session.run("""
            MATCH (n)
            RETURN id(n) as id, labels(n) as labels, properties(n) as props
            LIMIT 300
        """)

        nodes = []
        for record in nodes_result:
            nodes.append({
                "id": record["id"],
                "label": record["labels"][0] if record["labels"] else "Node",
                "title": str(record["props"])
            })

        # Lấy relationship
        rels_result = session.run("""
            MATCH (a)-[r]->(b)
            RETURN id(a) as source,
                   id(b) as target,
                   type(r) as type
            LIMIT 500
        """)

        edges = []
        for record in rels_result:
            edges.append({
                "from": record["source"],
                "to": record["target"],
                "label": record["type"]
            })

    return {
        "nodes": nodes,
        "edges": edges
    }
from neo4j import GraphDatabase
from app.services.embedding_service import embed_keywords

driver = GraphDatabase.driver(
    "bolt://localhost:7687",
    auth=("neo4j","password")
)

from neo4j import GraphDatabase
from app.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD

driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USER, NEO4J_PASSWORD)
)

'''
def sync_keywords(lesson_id, keywords, embeddings):

    if not keywords:
        return

    group_id = f"{lesson_id}-K01"

    with driver.session() as session:

        session.run("""
        MERGE (l:Lesson {id:$lesson_id})
        """, lesson_id=lesson_id)

        for i,(kw,emb) in enumerate(zip(keywords,embeddings)):

            keyword_id = f"{group_id}-{str(i+1).zfill(3)}"

            session.run("""
            MERGE (k:Keyword {id:$keyword_id})
            SET k.keyword=$kw,
                k.embedding=$embedding,
                k.lesson_id=$lesson_id,
                k.group_id=$group_id

            WITH k
            MATCH (l:Lesson {id:$lesson_id})
            MERGE (l)-[:HAS_KEYWORD]->(k)
            """,
            keyword_id=keyword_id,
            kw=kw,
            embedding=emb,
            lesson_id=lesson_id,
            group_id=group_id
            )
'''
def sync_keywords(lesson_id, keywords, embeddings):

    if not keywords:
        return

    group_id = f"{lesson_id}-K01"

    with driver.session() as session:

        # đảm bảo lesson node tồn tại
        session.run("""
        MERGE (l:Lesson {id:$lesson_id})
        """, lesson_id=lesson_id)

        # =============================
        # DELETE OLD KEYWORDS
        # =============================

        session.run("""
        MATCH (l:Lesson {id:$lesson_id})-[r:HAS_KEYWORD]->(k:Keyword)
        DETACH DELETE k
        """, lesson_id=lesson_id)

        # =============================
        # INSERT NEW KEYWORDS
        # =============================

        for i, (kw, emb) in enumerate(zip(keywords, embeddings)):

            keyword_id = f"{group_id}-{str(i+1).zfill(3)}"

            session.run("""
            CREATE (k:Keyword {
                id:$keyword_id,
                keyword:$kw,
                embedding:$embedding,
                lesson_id:$lesson_id,
                group_id:$group_id
            })

            WITH k
            MATCH (l:Lesson {id:$lesson_id})
            MERGE (l)-[:HAS_KEYWORD]->(k)
            """,
            keyword_id=keyword_id,
            kw=kw,
            embedding=emb,
            lesson_id=lesson_id,
            group_id=group_id
            )



'''
def sync_keywords(lesson_id, keywords, vector):

    with driver.session() as session:

        # lưu vector
        session.run(
        """
        MATCH (l:Lesson {id:$lesson_id})
        SET l.embedding=$vector
        """,
        lesson_id=lesson_id,
        vector=vector
        )

        for kw in keywords:

            session.run(
            """
            MERGE (k:Keyword {name:$name})

            WITH k

            MATCH (l:Lesson {id:$lesson_id})

            MERGE (l)-[:HAS_KEYWORD]->(k)
            """,
            name=kw,
            lesson_id=lesson_id
            )
'''

'''
from neo4j import GraphDatabase
from app.services.embedding_service import embed_keywords

driver = GraphDatabase.driver(
    "bolt://localhost:7687",
    auth=("neo4j","password")
)

def sync_keywords(self, lesson_id, keywords):

    vector = embed_keywords(keywords)

    with driver.session() as session:

        # lưu vector cho lesson
        session.run(
        """
        MATCH (l:Lesson {id:$lesson_id})
        SET l.vector=$vector
        """,
        lesson_id=lesson_id,
        vector=vector
        )

        # tạo keyword node
        for kw in keywords:

            session.run(
            """
            MERGE (k:Keyword {name:$name})

            WITH k

            MATCH (l:Lesson {id:$lesson_id})

            MERGE (l)-[:HAS_KEYWORD]->(k)
            """,
            name=kw,
            lesson_id=lesson_id
            )
'''
