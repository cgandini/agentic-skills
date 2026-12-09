# click.mp3

## Español

Generado con ffmpeg: dominio público / sin derechos de terceros. Es un tono sinusoidal de 30 ms a 2 kHz, con entrada y salida rápidas, mono, 44,1 kHz.

Comando exacto (podés regenerarlo o cambiarlo por un sonido tuyo):

## English

Generated with ffmpeg: public domain / no third-party rights. A 30 ms sine tone at 2 kHz with fast fade in and out, mono, 44.1 kHz.

Exact command (you can regenerate it or swap it for a sound of your own):

```bash
ffmpeg -y -f lavfi -i "sine=frequency=2000:duration=0.03:sample_rate=44100" \
  -af "afade=t=in:d=0.002,afade=t=out:st=0.006:d=0.024,volume=0.8" \
  -ac 1 -c:a libmp3lame -b:a 128k click.mp3
```
