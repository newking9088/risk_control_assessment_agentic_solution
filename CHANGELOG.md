# Changelog

Follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). See [Releasing](docs/releasing.md).

## [Unreleased]

### Fixed
- An assessment shows as in progress after step 1, and as completed after step 7. Before, the dashboard kept calling it not started
- **Create New Assessment** works on every page. Viewers, who can't create one, no longer see it
- The dialog for a new assessment stays open and says why if the server refuses it
- Signing out clears the pages, so the next person does not see what the last one loaded

## [0.1.1] - 2027-01-01

### Changed
- The npm packages are updated to versions with no known vulnerabilities

### Removed
- The unused `jspdf` and `html-to-image` packages

## [0.1.0] - 2027-01-01

The first release.

### Added
- A guided fraud risk assessment in seven steps. A model reads and labels, code rates, and a person reviews
- `uv run demo.py` starts the whole platform with a sample assessment. It needs no key and no settings file
- Sample packs for banking, e-commerce, and insurance
- Steps 3, 4, and 5 have a button that asks the model for suggestions
- The questionnaire marks each answer that was assumed, and lists them under **To check**
- The chat sees the summary and the risks of the open assessment
- Uploaded files are kept and can be downloaded
- An audit log of every change that a signed-in person makes
- Request limits, with a lower one for the steps that call the model
- Versioned images in the GitHub container registry

### Changed
- All pages and the backend use one set of rating rules
- A question that the model skips counts as yes, for a person to check. Before, it counted as no
- The overall rating of a control is its weaker side, worked out in code
- Step 1 offers one list of taxonomies, and step 3 uses the one you choose
- The default model address ends in `/v1`. If you set `OPENAI_API_URL`, add `/v1` to it
- Existing databases need the new SQL files. Run `make db-schema`

### Fixed
- Signing in from the page works
- A step that calls the model no longer stops everyone else
- Rating a risk no longer replaces its statement
- Corrected questionnaire answers reach step 3
- An open page no longer sends requests without a pause
- Files over 1 MB can be uploaded
- Creating a taxonomy and importing controls from the catalog work
- Sliders save when they are moved with the keyboard
- Going back to an earlier step no longer locks the later ones
- Text typed in step 1 stays while an earlier field is saved
- Step 3 loads its risks when it opens
- Step 6 shows the residual rating on a laptop screen, and the summary prints as a report

### Security
- The database keeps the data of each tenant apart. Queries run as a role that row-level security applies to
- Nobody can sign up, and a request can't set a role or a tenant
- A user without a tenant is refused
- Viewers can't change assessments or settings
- The application can add to the audit log but not change it

### Removed
- Settings for cloud storage that nothing used
- The separate Compose file for the full stack. Use `uv run demo.py`
