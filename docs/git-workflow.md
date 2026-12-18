# Git workflow

main holds stable releases. develop is the integration branch. Start each task from develop after updating it with a fast-forward pull. Use the branch names in the Phase 1 work plan.

For dependent work before a preceding pull request is merged, a task branch may be based on the previous task branch. Open the first pull request into develop, then retarget dependent pull requests to develop after their predecessors merge. Review the diff against the chosen base before publishing.

Use English Conventional Commits. Run the checks in the README and inspect the staged diff before committing. Push only the task branch to the verified origin and set its upstream. Never force-push shared branches. Merge through reviewed pull requests after required checks pass.
