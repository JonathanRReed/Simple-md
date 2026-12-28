// Compile as C and C++. The same filter runs in the two local walkers.
#include "search.h"
#include <assert.h>
int main(void) {
    assert(note_extension(".MARKDOWN") && !note_extension(".txt"));
    assert(search_candidate("/notes/Ferry.md", "/notes"));
    assert(!search_candidate("/notes/.private/Ferry.md", "/notes"));
    assert(!search_candidate("/notes-sibling/Ferry.md", "/notes"));
    assert(!strcmp(markers[6], ".git"));
    char root[] = "# comment\n/one.md\n*.mdx\n**/cache/\npart[1-3].md\n\\#name.md\n";
    char nested[] = "!boat.mdx\n!cache/file.md\r\n";
    Ignore a={NULL,0,root}, b={&a,4,nested}, c={&b,10,NULL};
    char *index=(char *)calloc(112,1);
    memcpy(index,"DIRC\0\0\0\2",8);
    index[11]=1;
    strcpy(index+74,"two/ship.mdx");
    ProjectFiles files=project_files(index,112);
    assert(files.count==1);
    assert(visible_file(&files,&b,"two/ship.mdx"));
    assert(!visible_file(&files,&b,"two/shore.mdx"));
    assert(visible_file(&files,&b,"two/boat.mdx"));
    assert(!visible_file(&files,&c,"two/cache/file.md"));
    assert(!visible_file(&files,&a,"#name.md"));
    assert(!visible_file(&files,&a,"part2.md"));
    assert(!visible_file(&files,&a,"one.md"));
    assert(visible_file(&files,&b,"two/one.md"));
    files.budget=1;
    assert(!visible_file(&files,&a,"one.md"));
    release_files(&files);
    files=project_files(NULL,0);
    assert(!files.count);
    release_files(&files);
}
