# git

Builds [giridharkannan.com/git](https://giridharkannan.com/git/), the list of my public projects.

- A project with a GitHub page is served at `/git/<repo>/`.
- A project without one redirects from `/git/<repo>/` to its repository.

`build.py` reads the repo list from GitHub, so a new public repo shows up by itself. The site rebuilds every day, on every push here, or from the Actions tab with "Run workflow".

A page in `docs/` or at the top of a repo is found automatically. One that lives elsewhere or needs a build step goes in `SPECIAL` in `build.py`.

To try it locally: `python build.py`, then look in `_site`.
