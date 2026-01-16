# Creating a GitHub Release

Follow these steps to make the AutoMailer.exe downloadable from GitHub:

## 1. Prepare the Release

1. **Build the exe** (already done):
   ```bash
   pyinstaller AutoMailer.spec
   ```
2. **Test the exe** thoroughly:
   - Run `dist\AutoMailer.exe`
   - Verify all features work

## 2. Create a GitHub Release

1. Go to your repository: https://github.com/Rahul-14507/email_automator

2. Click on **"Releases"** (right sidebar)

3. Click **"Draft a new release"**

4. Fill in the details:

   - **Tag version**: `v1.0.0` (or appropriate version)
   - **Release title**: `AutoMailer v1.0.0 - Initial Release`
   - **Description**:

     ```markdown
     ## What's New

     🎉 Initial release of AutoMailer - Desktop Email Automation Tool

     ### Features

     - ✅ Modern Desktop GUI with tabbed interface
     - ✅ Google Sheets & Google Docs integration
     - ✅ Dynamic PDF generation with Word templates
     - ✅ Smart duplicate prevention
     - ✅ Continuous monitoring mode
     - ✅ Email history tracking

     ### Download & Run

     1. Download `AutoMailer.exe` below
     2. Double-click to run (no installation needed)
     3. See [README](https://github.com/Rahul-14507/email_automator#readme) for usage guide

     ### Requirements

     - Windows 10/11
     - Microsoft Word (for PDF generation)
     - Gmail account with App Password

     ---

     **File Size**: ~88 MB (includes all Python dependencies)
     ```

5. **Upload the exe**:

   - Drag and drop `dist\AutoMailer.exe` into the "Attach binaries" section
   - OR click "Attach binaries" and select the file

6. Check **"Set as the latest release"**

7. Click **"Publish release"**

## 3. Update README Badge (Optional)

Add a download badge to README.md:

```markdown
[![Download](https://img.shields.io/github/v/release/Rahul-14507/email_automator)](https://github.com/Rahul-14507/email_automator/releases/latest)
```

## 4. Test the Download

1. Go to the Releases page
2. Click on the exe file
3. Verify it downloads correctly
4. Test the downloaded exe

## Done! 🎉

Users can now download AutoMailer.exe directly from:
`https://github.com/Rahul-14507/email_automator/releases`
