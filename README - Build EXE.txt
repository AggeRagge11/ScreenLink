SCREENLINK - BUILD A STANDALONE WINDOWS EXE
=============================================

This package lets GitHub's Windows build machine compile ScreenLink.exe.
You do NOT need Python installed on your own PC.

WHAT YOU NEED
- A GitHub account
- A web browser
- Your Windows PC and iPhone on the same Wi-Fi when using ScreenLink

BUILD THE EXE
1. Open https://github.com/new and create a repository named ScreenLink.
   You can keep it Private.
2. On the new repository page, choose "uploading an existing file".
3. Extract this ZIP, then upload the CONTENTS of the ScreenLink-EXE-Build
   folder. Make sure the .github folder is included. (It may be hidden in
   File Explorer; enable View > Show > Hidden items if needed.)
4. Commit the uploaded files.
5. In your GitHub repository, open the Actions tab.
6. Select "Build ScreenLink for Windows" on the left.
7. Click "Run workflow", then the green "Run workflow" button.
8. Wait for the run to finish successfully.
9. Open the completed workflow run. At the bottom, under Artifacts,
   download "ScreenLink-Windows".
10. Extract that download. It contains ScreenLink.exe.

RUN IT
- Double-click ScreenLink.exe.
- Press Start sharing.
- Scan the QR code using your iPhone camera.
- Open the link in Safari.
- Press Stop when finished.

IMPORTANT
- The build runs on GitHub's hosted Windows machine; Python is not installed
  on your computer as part of this process.
- GitHub account terms and age requirements apply.
- Windows Firewall may ask about network access. Allow Private networks only.
- ScreenLink is for your own trusted local Wi-Fi. Anyone who gets the
  temporary QR/link and can reach your PC on the local network may view
  your screen. Do not share it publicly.
- The EXE is unsigned, so Windows SmartScreen may show a warning. Only run
  the file you built from the source in your own repository.
- This is a first version, not a digitally signed commercial installer.
