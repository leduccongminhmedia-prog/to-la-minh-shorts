/* luoi_c.c - cắt tia với lưới tam giác (BVH), cho shape="mesh" của rbx3d.
   luoi.py tự biên dịch:  gcc -O3 -march=native -shared -fPIC luoi_c.c -o _luoi.so
   Tọa độ float32. Mỗi lưới: tam giác (n*9), pháp tuyến đỉnh (n*9). */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <float.h>

typedef struct { float lo[3], hi[3]; int left, right, start, count; } Nut;
typedef struct { int n; float *v; float *nm; Nut *nut; int nnut; int *idx; } Luoi;

static void hop(const float *v, int i, float lo[3], float hi[3]) {
    for (int k = 0; k < 3; k++) {
        float a = v[i*9+k], b = v[i*9+3+k], c = v[i*9+6+k];
        float mn = a < b ? a : b; mn = mn < c ? mn : c; float mx = a > b ? a : b; mx = mx > c ? mx : c;
        if (mn < lo[k]) lo[k] = mn; if (mx > hi[k]) hi[k] = mx;
    }
}
static float *g_tam; static int g_truc;
static int so_sanh(const void *a, const void *b) {
    float x = g_tam[*(const int*)a*3+g_truc], y = g_tam[*(const int*)b*3+g_truc];
    return (x > y) - (x < y);
}
static int dung(Luoi *L, float *tam, int start, int count) {
    int id = L->nnut++; Nut *n = &L->nut[id];
    for (int k = 0; k < 3; k++) { n->lo[k] = FLT_MAX; n->hi[k] = -FLT_MAX; }
    for (int i = start; i < start + count; i++) hop(L->v, L->idx[i], n->lo, n->hi);
    n->start = start; n->count = count; n->left = n->right = -1;
    if (count <= 4) return id;
    float clo[3] = {FLT_MAX, FLT_MAX, FLT_MAX}, chi[3] = {-FLT_MAX, -FLT_MAX, -FLT_MAX};
    for (int i = start; i < start + count; i++) for (int k = 0; k < 3; k++) {
        float c = tam[L->idx[i]*3+k]; if (c < clo[k]) clo[k] = c; if (c > chi[k]) chi[k] = c; }
    int ax = 0; float e = chi[0]-clo[0];
    if (chi[1]-clo[1] > e) { ax = 1; e = chi[1]-clo[1]; }
    if (chi[2]-clo[2] > e) { ax = 2; e = chi[2]-clo[2]; }
    if (e <= 0) return id;
    g_tam = tam; g_truc = ax; qsort(L->idx + start, count, sizeof(int), so_sanh);
    int half = count / 2;
    int l = dung(L, tam, start, half); int r = dung(L, tam, start + half, count - half);
    n = &L->nut[id]; n->left = l; n->right = r; n->count = 0;
    return id;
}

void *luoi_tao(const float *tri, const float *nrm, int n) {
    Luoi *L = (Luoi*)calloc(1, sizeof(Luoi)); L->n = n;
    L->v = (float*)malloc(sizeof(float)*9*n); memcpy(L->v, tri, sizeof(float)*9*n);
    L->nm = (float*)malloc(sizeof(float)*9*n); memcpy(L->nm, nrm, sizeof(float)*9*n);
    L->idx = (int*)malloc(sizeof(int)*n); for (int i = 0; i < n; i++) L->idx[i] = i;
    L->nut = (Nut*)malloc(sizeof(Nut)*(2*n+1)); L->nnut = 0;
    float *tam = (float*)malloc(sizeof(float)*3*n);
    for (int i = 0; i < n; i++) for (int k = 0; k < 3; k++) tam[i*3+k] = (tri[i*9+k]+tri[i*9+3+k]+tri[i*9+6+k]) / 3.f;
    dung(L, tam, 0, n); free(tam);
    return L;
}

void luoi_xoa(void *p) { Luoi *L = (Luoi*)p; free(L->v); free(L->nm); free(L->idx); free(L->nut); free(L); }

static inline int hop_tia(const Nut *n, const float o[3], const float inv[3], float tmax) {
    float t0 = 0.f, t1 = tmax;
    for (int k = 0; k < 3; k++) {
        float a = (n->lo[k]-o[k])*inv[k], b = (n->hi[k]-o[k])*inv[k];
        if (a > b) { float c = a; a = b; b = c; }
        if (a > t0) t0 = a; if (b < t1) t1 = b; if (t0 > t1) return 0;
    }
    return 1;
}

/* O: (nr*3) hoặc 3 số nếu mot_goc=1; D: (nr*3). t_ra: nr (FLT_MAX = trượt). n_ra: nr*3 hoặc NULL.
   tg_ra: nr chỉ số tam giác (-1 = trượt) hoặc NULL; bc_ra: nr*2 tọa độ trọng tâm (u, v) hoặc NULL (để lấy UV texture). */
void luoi_cat(void *p, const float *O, int mot_goc, const float *D, int nr, float *t_ra, float *n_ra, int *tg_ra, float *bc_ra) {
    Luoi *L = (Luoi*)p; int st[128];
    for (int r = 0; r < nr; r++) {
        const float *o = mot_goc ? O : O + 3*r; const float *d = D + 3*r;
        float inv[3]; for (int k = 0; k < 3; k++) inv[k] = 1.f / (fabsf(d[k]) > 1e-12f ? d[k] : (d[k] >= 0 ? 1e-12f : -1e-12f));
        float best = FLT_MAX; int bt = -1; float bu = 0, bv = 0; int sp = 0; st[sp++] = 0;
        while (sp) {
            const Nut *n = &L->nut[st[--sp]];
            if (!hop_tia(n, o, inv, best)) continue;
            if (n->left < 0) {
                for (int q = n->start; q < n->start + n->count; q++) {
                    int i = L->idx[q]; const float *v0 = L->v + 9*i, *v1 = v0 + 3, *v2 = v0 + 6;
                    float e1[3] = {v1[0]-v0[0], v1[1]-v0[1], v1[2]-v0[2]}, e2[3] = {v2[0]-v0[0], v2[1]-v0[1], v2[2]-v0[2]};
                    float pv[3] = {d[1]*e2[2]-d[2]*e2[1], d[2]*e2[0]-d[0]*e2[2], d[0]*e2[1]-d[1]*e2[0]};
                    float det = e1[0]*pv[0]+e1[1]*pv[1]+e1[2]*pv[2];
                    if (fabsf(det) < 1e-12f) continue;
                    float id = 1.f/det; float tv[3] = {o[0]-v0[0], o[1]-v0[1], o[2]-v0[2]};
                    float u = (tv[0]*pv[0]+tv[1]*pv[1]+tv[2]*pv[2])*id; if (u < 0.f || u > 1.f) continue;
                    float qv[3] = {tv[1]*e1[2]-tv[2]*e1[1], tv[2]*e1[0]-tv[0]*e1[2], tv[0]*e1[1]-tv[1]*e1[0]};
                    float v = (d[0]*qv[0]+d[1]*qv[1]+d[2]*qv[2])*id; if (v < 0.f || u + v > 1.f) continue;
                    float t = (e2[0]*qv[0]+e2[1]*qv[1]+e2[2]*qv[2])*id;
                    if (t > 1e-3f && t < best) { best = t; bt = i; bu = u; bv = v; }
                }
            } else if (sp < 126) { st[sp++] = n->left; st[sp++] = n->right; }
        }
        t_ra[r] = best;
        if (tg_ra) tg_ra[r] = bt;
        if (bc_ra) { bc_ra[2*r] = bu; bc_ra[2*r+1] = bv; }
        if (n_ra) {
            if (bt < 0) { n_ra[3*r] = n_ra[3*r+1] = n_ra[3*r+2] = 0.f; continue; }
            const float *a = L->nm + 9*bt; float w0 = 1.f-bu-bv, nx = w0*a[0]+bu*a[3]+bv*a[6], ny = w0*a[1]+bu*a[4]+bv*a[7], nz = w0*a[2]+bu*a[5]+bv*a[8];
            float l = sqrtf(nx*nx+ny*ny+nz*nz) + 1e-12f; nx /= l; ny /= l; nz /= l;
            if (nx*d[0]+ny*d[1]+nz*d[2] > 0) { nx = -nx; ny = -ny; nz = -nz; }   /* hai mặt: luôn quay về phía tia */
            n_ra[3*r] = nx; n_ra[3*r+1] = ny; n_ra[3*r+2] = nz;
        }
    }
}
