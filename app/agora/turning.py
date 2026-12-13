"""Turning points: the understanding confirmed, a council's result confirmed, a step finished.

A feature that leaves something behind at each turning point (rule 7: a short brief) adds
its function to HOOKS; Agora calls each one with the project's id. A hook that fails
does not stop the turning point itself.
"""

HOOKS: list = []


def point(project_id: int) -> None:
    for hook in list(HOOKS):
        try:
            hook(project_id)
        except Exception as error:          # noqa: BLE001  a brief that cannot be written never blocks the work
            print(f"Agora: a turning point's hook failed: {error}")
