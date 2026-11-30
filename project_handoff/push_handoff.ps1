# Run from the UNSW_Panda repo root in PowerShell:  .\project_handoff\push_handoff.ps1
$ErrorActionPreference = "Stop"
git checkout -b project-handoff
# new-account bundle (force-add .pt checkpoints, which .gitignore excludes)
git add project_handoff
git add -f project_handoff/code/ls22/out/ck/*.pt
git commit -m "Add project handoff bundle (docs, memory, code, transcript) for continuing in a new Claude account"
git push -u origin project-handoff
Write-Host "Pushed branch project-handoff. Merge to master on GitHub if you want it on the default branch."
