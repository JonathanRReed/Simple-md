// Hosts enumerate local files and own their handles. Never run a project program.
// The fallback walker reads only ordinary .gitignore files and v2/v3 index entries.
#pragma once
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <stdbool.h>
enum { scan_limit = 20000, scan_depth = 6, scan_roots = 32, path_batch = 8192 };
static const char *const markers[] = {
    "astro.config.mjs", "astro.config.ts", "astro.config.js", "astro.config.cjs",
    "astro.config.mts", "astro.config.cts", ".git", "package.json", "mkdocs.yml", "hugo.toml", "_config.yml"
};
static bool note_extension(const char *ext) {
    if (!ext) return false;
    char lower[10];
    size_t n = strlen(ext);
    if (n >= sizeof lower) return false;
    for (size_t i=0; i<=n; ++i)
        lower[i] = ext[i] >= 'A' && ext[i] <= 'Z' ? ext[i]+32 : ext[i];
    return !strcmp(lower,".md") || !strcmp(lower,".mdx") || !strcmp(lower,".markdown") ||
           !strcmp(lower,".mdown") || !strcmp(lower,".mkd");
}
static bool search_candidate(const char *file, const char *guard) {
    size_t n = strlen(guard);
    return !strncmp(file, guard, n) && file[n]=='/' && !strstr(file,"/.") && !strstr(file,"/Library/") &&
           !strstr(file,"/Cache/") && !strstr(file,"/node_modules/") && !strstr(file,".app/") &&
           note_extension(strrchr(file,'.'));
}

// Keep an explicit budget for wildcard backtracking and each whole walk.
typedef struct Ignore {
    const struct Ignore *parent;
    size_t base;
    char *lines;
} Ignore;
static bool wildcard(const char *p, const char *end, const char *s, unsigned *budget, int depth) {
    if (depth > 32) return false;
    while (p < end) {
        if (!*budget) return false;
        --*budget;
        if (*p == '*') {
            bool tree = p+1 < end && p[1]=='*';
            while (p<end && *p=='*') ++p;
            if (tree && p<end && *p=='/') {
                ++p;
                if (wildcard(p,end,s,budget,depth+1)) return true;
                while (*s && *budget) {
                    --*budget;
                    if (*s++=='/' && wildcard(p,end,s,budget,depth+1)) return true;
                }
                return false;
            }
            if (p==end) return tree || !strchr(s,'/');
            for (;;) {
                if (wildcard(p,end,s,budget,depth+1)) return true;
                if (!*budget || !*s || (!tree && *s=='/')) break;
                --*budget;
                ++s;
            }
            return false;
        }
        if (!*s) return false;
        if (*p=='?' && *s!='/') { ++p; ++s; continue; }
        if (*p=='[' && *s!='/') {
            const char *close=(const char *)memchr(p,']',end-p);
            if (close) {
                ++p;
                bool negate = p<close && (*p=='!' || *p=='^'), found=false;
                if (negate) ++p;
                while (p<close) {
                    char lo=*p++, hi=lo;
                    if (close-p>=2 && *p=='-') { hi=p[1]; p+=2; }
                    if (lo<=*s && *s<=hi) found=true;
                }
                if (negate==found) return false;
                p=close+1;
                ++s;
                continue;
            }
        }
        if (*p=='\\' && p+1<end) ++p;
        if (*p++ != *s++) return false;
    }
    return !*s;
}
static bool excluded(const Ignore *rules, const char *path, bool folder, unsigned *budget) {
    bool skip=rules && rules->parent && excluded(rules->parent,path,folder,budget);
    if (!rules || !rules->lines) return skip;
    const char *relative = path+rules->base, *leaf=strrchr(relative,'/');
    leaf = leaf ? leaf+1 : relative;
    for (const char *next=rules->lines; *next;) {
        const char *p=next, *end=strchr(p,'\n');
        if (!end) end=p+strlen(p);
        next=end+(*end!=0);
        if ((size_t)(end-p)>=*budget) { *budget=0; return true; }
        *budget-=end-p+1;
        while (end>p && (end[-1]=='\r' || (end[-1]==' ' && (end-p<2 || end[-2]!='\\')))) --end;
        if (end==p || *p=='#') continue;
        bool include=*p=='!';
        if (include) ++p;
        if (end>p && end[-1]=='/') {
            if (!folder) continue;
            --end;
        }
        bool anchored=memchr(p,'/',end-p)!=NULL;
        if (p<end && *p=='/') ++p;
        if (p<end && wildcard(p,end,anchored?relative:leaf,budget,0)) skip=!include;
    }
    return skip || !*budget;
}

// Use a sorted list of names only. Ignore extensions and never trust paths from
// the index to open files. Hosts verify every directory entry independently.
typedef struct {
    char *data;
    const char **tracked;
    size_t count;
    unsigned budget;
} ProjectFiles;
static int compare_paths(const void *a, const void *b) {
    return strcmp(*(const char *const *)a, *(const char *const *)b);
}
static ProjectFiles project_files(char *data, size_t n) {
    ProjectFiles files={data,NULL,0,64u<<20};
    if (n<32 || !data || memcmp(data,"DIRC\0\0\0",7) || (data[7]!=2 && data[7]!=3)) return files;
    const unsigned char *s=(const unsigned char *)data;
    unsigned count=((unsigned)s[8]<<24) | (s[9]<<16) | (s[10]<<8) | s[11];
    if (!count || count>scan_limit || count>(n-32)/64) return files;
    files.tracked=(const char **)calloc(count,sizeof(char *));
    if (!files.tracked) return files;
    for (size_t pos=12; files.count<count && pos+62<n-20;) {
        size_t start=pos+62+((s[pos+60]&64) ? 2 : 0);
        if (start>=n-20) break;
        const char *zero=(const char *)memchr(data+start,0,n-20-start);
        if (!zero || zero==data+start) break;
        files.tracked[files.count++]=data+start;
        pos+=((zero-data-pos)+8)&~(size_t)7;
    }
    qsort(files.tracked,files.count,sizeof(char *),compare_paths);
    return files;
}
static void release_files(ProjectFiles *files) {
    free(files->tracked);
    free(files->data);
}
static bool visible_file(ProjectFiles *files, const Ignore *rules, const char *path) {
    if (files->count && bsearch(&path,files->tracked,files->count,sizeof(char *),compare_paths)) return true;
    // A negation cannot bring a file back under an ignored directory.
    if (strlen(path)>4096) return false;
    for (const Ignore *level=rules; level; level=level->parent)
        if (level->parent && level->base && level->base<=4096) {
            char dir[4097];
            memcpy(dir,path,level->base-1);
            dir[level->base-1]=0;
            if (excluded(level->parent,dir,true,&files->budget)) return false;
        }
    return !excluded(rules,path,false,&files->budget);
}
