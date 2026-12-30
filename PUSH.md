# Creating the repo and pushing

The repository could not be created from the agent session, so these two
steps are yours. Everything else is done: the tree is committed on `main`.

## Option A, GitHub CLI

```bash
cd ai-for-public-policy
gh repo create techwithshadab/ai-for-public-policy --public --source=. --push
```

## Option B, browser plus git

1. Create an empty public repo at https://github.com/new named
   `ai-for-public-policy`. Do not add a README, .gitignore or licence; the
   tree already has them.
2. Then:

```bash
cd ai-for-public-policy
git remote add origin https://github.com/techwithshadab/ai-for-public-policy.git
git branch -M main
git push -u origin main
```

## Check it works after pushing

```bash
pip install -r requirements.txt
make test     # 7 tests
make all      # every terminal demo
make demo     # the Streamlit app
```
