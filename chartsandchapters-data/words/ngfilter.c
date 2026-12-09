/* ngfilter: stream filter for Google Books Ngram v3 1-gram shards.
   stdin : decompressed shard lines  "token\tyear,match,volumes\tyear,match,volumes..."
   argv1 : totalcounts-1 file of the same language (year,match,pages,volumes triplets)
   argv2 : minimum frequency per million that the token must reach in at least one
           20-year period (1800-1819 ... 2000-2019) whose corpus has >= 2e8 tokens
   stdout: "token\tc1800\tc1801...\tc2019" (match counts, 0 when absent) for every
           token that has no '_' (POS-tagged rows are subsets of the plain row and are
           skipped) and no ASCII digit, and that passes the threshold.            */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define Y0 1800
#define NY 220
#define NP 11
int main(int argc, char **argv) {
  if (argc < 3) { fprintf(stderr, "usage: ngfilter totalcounts fmin\n"); return 1; }
  double ptot[NP] = {0}; FILE *tf = fopen(argv[1], "r"); if (!tf) { perror("totals"); return 1; }
  long long y, m, p, v; int c;
  while ((c = fscanf(tf, " %lld,%lld,%lld,%lld", &y, &m, &p, &v)) == 4)
    if (y >= Y0 && y < Y0 + NY) ptot[(y - Y0) / 20] += (double)m;
  fclose(tf);
  double fmin = atof(argv[2]) / 1e6;
  char *line = NULL; size_t cap = 0; ssize_t n; long long cnt[NY];
  while ((n = getline(&line, &cap, stdin)) > 0) {
    char *tab = memchr(line, '\t', n); if (!tab) continue;
    int bad = 0;
    for (char *q = line; q < tab; q++) if (*q == '_' || (*q >= '0' && *q <= '9')) { bad = 1; break; }
    if (bad) continue;
    memset(cnt, 0, sizeof cnt);
    double ps[NP] = {0};
    char *q = tab;
    while (q && *q == '\t') {
      q++; char *e; long long yy = strtoll(q, &e, 10); if (*e != ',') break; q = e + 1;
      long long mm = strtoll(q, &e, 10); q = e;
      if (*q == ',') { q++; strtoll(q, &e, 10); q = e; }
      if (yy >= Y0 && yy < Y0 + NY) { cnt[yy - Y0] += mm; ps[(yy - Y0) / 20] += (double)mm; }
    }
    int keep = 0;
    for (int i = 0; i < NP; i++) if (ptot[i] >= 2e8 && ps[i] / ptot[i] >= fmin) { keep = 1; break; }
    if (!keep) continue;
    fwrite(line, 1, tab - line, stdout);
    for (int i = 0; i < NY; i++) printf("\t%lld", cnt[i]);
    putchar('\n');
  }
  return 0;
}
