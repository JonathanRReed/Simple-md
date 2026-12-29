# Reading pages in their projects

## Selection rule

I used the 30 development files and the last 50 held files for development.
For the next 50 I fixed [the repository order and filters](proof/select_pages.py)
before reading any of their pages. Use the first ten accessible, complete
default-branch trees with five distinct eligible files each. Reject every
project and blob in the previous MDX manifests. Take regular .mdx files
of 450 to 5,000 bytes in the documentation directories named in the
script, outside tests and fixtures. Sort on SHA-256 of the path.
Use a shallow checkout at the recorded commit for each project.

Before looking at results, freeze the reader. Render once in each theme
and export one full article per page. Check words in order, code,
filenames, panel labels, meaningful properties, imports and pictures.
Ignore comments, declarations, styling and generated list numbers.
A label does not replace a missing live demo. Count uncertain cases
as misses. Put a miss under code only if producing the content requires
runtime behavior. Count missing files, unsupported static forms and
mixed cases against the reader.

The first 40 names yielded nine projects. I extended the list after
React Navigation without changing any filters or looking at the pages.
The anonymous GitHub tree API ran out of requests, so I used shallow
Git object databases and checked file sizes without opening their text.
