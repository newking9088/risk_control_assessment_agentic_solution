# ADR 008: The backend makes the summary and the PDF report

**Status:** Accepted

## Context

The summary page worked out the overall ratings in the browser, and the only report was a printout of that page. A report that people sign has to look the same on every computer, and must not disagree with the page.

## Decision

The backend makes the summary from the saved ratings. The page shows it, and ReportLab draws the PDF report from it. Text from people, documents, and models is escaped, because ReportLab reads markup in a paragraph and an image tag would open a file or an address.

## Trade-offs

- One new backend dependency. A printout needed none, but depended on the browser and cut tables and charts across pages.
- A browser renderer on the server would reuse the page's styles, but would add a large program to the image.
- The report uses the built-in Helvetica font, which covers Western European languages only. Other scripts need a font file in the image.
