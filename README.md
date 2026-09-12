# Team Al-Nahrain-IRAQ 2026 Software

If your team competes in the [**Software & AI** village](https://villages.igem.org) or wants to
apply for the [**Best Software** award](https://competition.igem.org/judging/awards/special), you **MUST** host all the
source code of your team's software tool in this repository, `main` branch. By the **Wiki Freeze**, a
[release](https://docs.gitlab.com/ee/user/project/releases/) will be automatically created as the judging artifact of
this software tool. You will be able to keep working on your software after the Grand Jamboree.

See the [Software Project](https://teams.igem.org/go/deliverables/software) page for the full requirements (including the
open-source license requirement; note that **Software & AI** village teams are not eligible for the Best Software award).

> If your team does not have any software tool, you can totally ignore this repository. If left unchanged, this
repository will be automatically deleted by the end of the season.

> **Using an AI assistant (e.g. Claude Code)?** Please read [.claude/RESPONSIBLE_AI_USE.md](.claude/RESPONSIBLE_AI_USE.md) first. You remain fully responsible for everything you commit: don't misrepresent what your tool does, never commit secrets, and review every change.

> **AI use disclosure:** Parts of Engine 2's code and documentation were drafted with the help of Claude Code (Anthropic), reviewed and edited by the team before being committed. No AI model is used at runtime by the tool itself — differential expression is computed by [pydeseq2](https://pydeseq2.readthedocs.io/), a deterministic statistical package, not a machine-learning model. Limitations: AI-assisted contributions were not independently re-derived from first principles and are subject to the same review as any other change.

## Description
Let people know what your project can do specifically. Provide context and add a link to any reference visitors might
be unfamiliar with (for example your team wiki). A list of Features or a Background subsection can also be added here.
If there are alternatives to your project, this is a good place to list differentiating factors.

## Installation
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage
Engine 2 is a local web app (`engine2/`), served with `uvicorn`:

```
uvicorn engine2.app:app --reload
```

Then check `http://127.0.0.1:8000/health` for a status response.

Run the test suite with:

```
pytest
```

Type-check `engine2/` with:

```
mypy
```

## Documentation
`docs/` holds the project's working design documentation — architecture,
domain glossary, ADRs, specs, and engineering log. These are **working
drafts**, updated as Engine 2 evolves, not a finished or stable reference.

## Data and large files
Keep this repository for **source code**. For datasets, machine-learning model weights, large media, and other heavy
artifacts, use [Zenodo](https://teams.igem.org/go/deliverables/software/zenodo) — it gives each upload a citable DOI and
is the recommended long-term archive for iGEM teams. Reference your Zenodo records from this README so judges and future
teams can find them.

## Contributing
State if you are open to contributions and what your requirements are for accepting them.

For people who want to make changes to your project, it's helpful to have some documentation on how to get started.
Perhaps there is a script that they should run or some environment variables that they need to set. Make these steps
explicit. These instructions could also be useful to your future self.

You can also document commands to lint the code or run tests. These steps help to ensure high code quality and reduce
the likelihood that the changes inadvertently break something. Having instructions for running tests is especially
helpful if it requires external setup, such as starting a Selenium server for testing in a browser.

## Authors and acknowledgment
Show your appreciation to those who have contributed to the project.

## License
This repository is licensed under the [Apache License 2.0](LICENSE) — a permissive
open-source license recommended for software (Creative Commons licenses are *not*
intended for source code). You are free to use, modify, and distribute this software,
provided you keep the license and attribution notices. If you prefer different terms
for your own tool, you may replace this license, but it must remain an
[OSI-approved open-source license](https://opensource.org/licenses).

