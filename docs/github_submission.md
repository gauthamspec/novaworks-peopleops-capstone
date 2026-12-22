# GitHub submission

The source folder is initialized as a Git repository and contains the capstone implementation commit. To publish it to your GitHub account:

```bash
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPOSITORY>.git
git push -u origin main
```

Create an empty private/public repository on GitHub first. Do not commit `.env` files, access tokens, production data, or local database files. The `.gitignore` excludes local environment files and runtime data. After pushing, enable GitHub Actions/CI and add deployment secrets in repository settings rather than in source code.
