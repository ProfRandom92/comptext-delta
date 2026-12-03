# Repo-only Codex Cloud smoke test

This is a handoff for a future, explicitly available environment, not evidence that a cloud task has run. The Dot computer, a visible cloud thread and a Codex Cloud environment are different facilities.

In [Codex Cloud](https://learn.chatgpt.com/docs/environments/cloud-environments), use Work in → Cloud → Select environment → Create environment, and select only the private CompText Delta repository. Connect GitHub if prompted. Review the environment and Publish, then start a single task for the smoke test only if included runtime is confirmed. No additional infrastructure, GPU, external services, access tokens, patient data or historical raw artifacts. Only Git repository source and synthetic fixtures. Leave network off during the task if feasible and do not push from the smoke test.

Record the pinned revision (`git rev-parse HEAD`), Python version, output and exit status of `python -B -m unittest discover -s tests -v`. Return nonsensitive log lines and the task identifier; record any failing tests. A repeat on a new task tests resumability separately from a successful first run.
