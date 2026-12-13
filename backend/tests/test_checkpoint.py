
from app.agents.checkpoint import CheckpointManager


def test_save_checkpoint():

    manager = CheckpointManager()

    state = {
        "status": "running",
        "results": {
            "task_1": {
                "status": "completed"
            }
        }
    }

    manager.save("execution-001", state)

    checkpoint = manager.load("execution-001")

    assert checkpoint is not None
    assert checkpoint["state"]["status"] == "running"


def test_load_missing_checkpoint():

    manager = CheckpointManager()

    assert manager.load("unknown-id") is None


def test_delete_checkpoint():

    manager = CheckpointManager()

    manager.save("execution-001", {"status": "completed"})

    manager.delete("execution-001")

    assert manager.load("execution-001") is None
