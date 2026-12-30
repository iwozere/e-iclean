; Remove the Python files of the previous version, which the new one may no longer have.
!macro NSIS_HOOK_PREINSTALL
  RMDir /r "$INSTDIR\cableroll-backend\_internal"
!macroend
