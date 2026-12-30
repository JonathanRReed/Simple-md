// The editor lends one piece at a time. Keep independent copies so growing a
// note never recopies the previous pieces on the page thread. A UTF-8 scalar
// split by the editor travels with the next piece.
#include <stdlib.h>
#include <string.h>
typedef struct FindPiece {
    struct FindPiece *next;
    size_t size;
    char *data;
} FindPiece;

typedef struct {
    FindPiece *head, *tail;
    size_t bytes, pending;
    char carry[4];
} FindInput;

static void free_input(FindInput *input) {
    while (input->head) {
        FindPiece *piece=input->head;
        input->head=piece->next;
        free(piece);
    }
}

static bool copy_input(FindInput *input,const uint8_t *data,size_t n,bool last) {
    if (!n) return !last || !input->pending;
    FindPiece *piece=(FindPiece *)malloc(sizeof(FindPiece)+input->pending+n+1);
    if (!piece) return false;
    piece->next=NULL;
    piece->data=(char *)(piece+1);
    memcpy(piece->data,input->carry,input->pending);
    memcpy(piece->data+input->pending,data,n);
    n+=input->pending;
    size_t start=n-1;
    while (start && n-start<4 && (piece->data[start]&0xc0)==0x80) --start;
    unsigned char lead=piece->data[start];
    size_t length=lead<128?1:lead<224?2:lead<240?3:4;
    input->pending=n-start<length?n-start:0;
    if (input->pending && last) { free(piece); return false; }
    piece->size=n-input->pending;
    memcpy(input->carry,piece->data+piece->size,input->pending);
    piece->data[piece->size]=0;
    input->bytes+=piece->size;
    if (input->tail) input->tail->next=piece;
    else input->head=piece;
    input->tail=piece;
    return true;
}

// Prefix matching stays linear for repeated text and across piece boundaries.
// The caller folds case using the same rules as its native search.
typedef struct {
    uint16_t query[2048], prefix[2048];
    size_t size, matched;
} Literal;

static void literal_start(Literal *word,size_t size) {
    word->size=size;
    word->matched=0;
    word->prefix[0]=0;
    for (size_t i=1,k=0;i<size;i++) {
        while (k && word->query[k]!=word->query[i]) k=word->prefix[k-1];
        if (word->query[k]==word->query[i]) ++k;
        word->prefix[i]=(uint16_t)k;
    }
}

static inline bool literal_next(Literal *word,uint16_t unit) {
    size_t k=word->matched;
    while (k && word->query[k]!=unit) k=word->prefix[k-1];
    if (word->query[k]==unit) ++k;
    word->matched=k==word->size?0:k;
    return k==word->size;
}
