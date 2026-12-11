"""Multi-agent dispatch without double dispatch: one ACTIVE mission per village,
enforced by a Relate uniqueness constraint, claimed inside a transaction."""
import relate

SETUP = "CREATE CONSTRAINT active_mission_village IF NOT EXISTS FOR (m:ActiveMission) REQUIRE m.village IS UNIQUE"


def setup(db):
    db.execute(SETUP)


def claim(db, agent, village, vehicle="truck"):
    db.autocommit = False
    try:
        db.execute("MATCH (v:Village {name: $v}) CREATE (m:ActiveMission {village: $v, agent: $a, vehicle: $c, status: 'active'}) "
                   "CREATE (m)-[:TO]->(v)", {"v": village, "a": agent, "c": vehicle})
        db.commit()
        return True
    except Exception:
        db.rollback()
        return False
    finally:
        db.autocommit = True
