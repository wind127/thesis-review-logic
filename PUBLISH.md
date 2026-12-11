# Publish to GitHub (maintainer)

Target repository: `wind127/thesis-review-logic` (public; not yet created at package delivery).

The fresh ZIP contains only original implementation/docs and synthetic examples. The proposed license is MIT. Review the license and public files before publishing. No manuscript, private corpus, third-party code or credentials should be uploaded.

Windows PowerShell, with Git and GitHub CLI installed:

```powershell
gh auth login
powershell -ExecutionPolicy Bypass -File .\publish.ps1
```

The script checks the authenticated login and every listed checksum, creates the initial Git commit, then creates the public repository and pushes it. It stages only checksum-listed files, not the user's extra local files. It refuses an existing local `.git`; `gh repo create` refuses an existing remote repository. If the Git commit fails, configure your Git author name/email, then use a fresh extraction. If the remote was created but push failed, inspect the remote before retrying. Never enter your password or personal access token into a chat.

Alternatively create an empty public repository at https://github.com/new, then push the reviewed, committed source with Git, or enable GitHub access to the new repository and use a connected coding agent. Do not upload the private V2.0 archive.
