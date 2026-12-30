# Microsoft Store version

A package (MSIX) of the app for the Microsoft Store. It has not been submitted yet.

## Differences from the installer

| | Installer | Store |
|---|---|---|
| Database and logs | `%APPDATA%\CableRoll`, kept when uninstalling | `%LOCALAPPDATA%\Packages\<package>\LocalState`, **deleted by Windows when uninstalling** |
| Copied photos | In the folder that the user chose | The same. Uninstalling never deletes them |
| Updates | New installer | By the Store |
| Signature | None, so SmartScreen warns | By the Store |

Both can be installed next to each other. They do not share their data, so each has its own list of copied photos. The
backend finds out by itself which version it is (`app/utils/app_dirs.py`).

## Build and try it

`./build-store.ps1` needs the Windows SDK and creates `dist\store\CableRoll-Test-x.y.z.msix`. The package is not signed,
because the Store does that. To try it without the Store:

1. Turn on **Developer Mode** in the Windows settings.
2. Register the folder that the package was made from. It has to stay where it is:

   ```powershell
   Add-AppxPackage -Register dist\store\package\AppxManifest.xml
   ```
3. Start **CableRoll** from the Start menu.

To remove it with its data: `Get-AppxPackage CableRoll.Test | Remove-AppxPackage`

## Submission

1. The name CableRoll is reserved in [Partner Center](https://partner.microsoft.com/dashboard), for the publisher Kosyrev Apps.
   Check it for trademarks before publishing (project_specification.md §9, question 6).
2. Build the package with `./build-store.ps1 -Submission`. It creates `dist\store\CableRoll-x.y.z.msix` with the values from
   **Product identity** there.
3. Run the Windows App Certification Kit on the package.
4. Upload the package and fill in the listing:
   - Privacy policy: `https://github.com/CableRoll/cableroll/blob/main/PRIVACY.md`. Update it whenever the app stores or sends
     something new.
   - Say at the start of the description that connecting an iPhone needs Apple's driver, from the free "Apple Devices" app.
     The Store requires naming such dependencies.
   - Do not suggest that the app comes from Apple. "iPhone" may only describe what it works with.
   - Reason for `runFullTrust`: CableRoll is a desktop program that talks to an iPhone through Apple's USB service, writes
     to the folder that the user chooses, and turns off USB power saving while it runs if the user
     allows it.
   - Support contact: `cableroll@outlook.com`.
   - License terms: GPL-3.0-or-later, with a link to the source code. `pymobiledevice3` requires a GPL license.
   - Credit line: "iPhone is a trademark of Apple Inc., registered in the U.S. and other countries and regions."
   - Name the dependency on Apple's driver in the certification notes too (policy 10.2.4). It is allowed case by case.
   - Note for the testers: without an iPhone, **Clean My Library** works with any folder of pictures.

The Store does not accept versions that start with 0, and every upload needs a higher version.
