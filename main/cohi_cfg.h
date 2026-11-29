/*
 * cohi_cfg.h - "#COHI"-Direktiven in Playlists (Kommentarzeilen, andere m3u-Programme ignorieren sie).
 *
 *   #COHI dacbits=12 offset=on gain=0.6 maxrate=10 cores=auto
 *   #COHI once
 *
 *   dacbits=8|8in16|10|12|14|16   Format wie "DAC Bits" im COHIRADIAStreamer: 8 = Bytes (8-Bit-Bus), alle anderen
 *                       = int16 im Zweierkomplement, UNTEN buendig (Bits 0..N-1), 16-Bit-Bus; 8in16 = 8-Bit-Pegel im
 *                       16-Bit-Wort (auch "816").  width=8|16 ist die Kurzform fuer dacbits=8|16.
 *   offset=on|off       Offset-Binary-DAC (+2^(N-1))
 *   gain=auto|0.01..4   AGC bzw. fester Gain           maxrate=1..40   max. PARLIO-Takt in MHz
 *   cores=auto|1|2      Mischer auf zwei Cores         once            Autoplay nur einmal (statt Endlosschleife)
 *
 * Trenner: Leerzeichen, Tab oder Komma.  Mehrere Zeilen sind erlaubt, spaeter ueberschreibt frueher.
 * Unbekannte Schluessel oder ungueltige Werte werden gemeldet und ignoriert.
 * Reines C ohne IDF-Abhaengigkeit (Host-Test).
 */
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define COHI_MAX_WARN 4

typedef struct {
    bool     has_dacbits; int      dacbits;          /* 8, 816, 10, 12, 14, 16 */
    bool     has_offset;  bool     offset;
    bool     has_gain;    bool     agc;  float gain;
    bool     has_maxrate; uint32_t maxrate_hz;
    bool     has_cores;   int      cores;            /* 0 = auto */
    bool     once;
    int      nwarn;
    char     warn[COHI_MAX_WARN][96];
} cohi_cfg_t;

/* DAC-Bit-Formate (Codes wie im COHIRADIAStreamer: 816 = "8 Bit in 16 Bit"). */
int         cohi_parse_dacbits(const char *v);          /* "12" -> 12, "8in16"/"816" -> 816, sonst 0 */
const char *cohi_dacbits_name(int code);                /* 816 -> "8in16" */
int         cohi_dacbits_effective(int code);           /* wirksame Bits N: 816 -> 8 */
int         cohi_dacbits_bus(int code);                 /* PARLIO-Busbreite: 8 -> 8, sonst 16 */

void cohi_cfg_init(cohi_cfg_t *c);
/* text: Direktiven (mit oder ohne fuehrendes "#COHI"), beliebig viele Zeilen/Tokens. */
void cohi_cfg_parse(cohi_cfg_t *c, const char *text);
/* Kurzbeschreibung der gesetzten Direktiven fuer die Konsole, z. B. "width=8 offset=an gain=0.60 once". */
void cohi_cfg_describe(const cohi_cfg_t *c, char *out, unsigned n);
