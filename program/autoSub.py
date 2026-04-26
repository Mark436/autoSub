import argparse
import os
from faster_whisper import WhisperModel


def format_timestamp(seconds, ass=False):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if not ass:
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    centis = int((seconds - int(seconds)) * 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"

def group_words(words, max_words, max_chars):
    groups = []
    current_group = []
    start_time = None
    last_end = None

    for word in words:
        word_text = word.word.strip()

        if not current_group:
            start_time = word.start

        test_line = " ".join(current_group + [word_text])

        if len(current_group) < max_words and len(test_line) <= max_chars:
            current_group.append(word_text)
            last_end = word.end
        else:
            groups.append((start_time, last_end, " ".join(current_group)))
            current_group = [word_text]
            start_time = word.start
            last_end = word.end

    if current_group:
        groups.append((start_time, last_end, " ".join(current_group)))

    return groups
def generate_srt(segments, output_file, shorts=True):
  with open(output_file, "w", encoding="utf-8") as file:
    index = 1

    for segment in segments:
      if not segment.words:
        continue

      if shorts:
        groups = group_words(segment.words, max_words=3, max_chars=28)
      else:
        groups = group_words(segment.words, max_words=10, max_chars=50)

      for start, end, text in groups:
        file.write(f"{index}\n")
        file.write(f"{format_timestamp(start)} --> {format_timestamp(end)}\n")
        file.write(f"{text}\n\n")
        index += 1

def generate_ass(segments, output_file, shorts=True):
  with open(output_file, "w", encoding="utf-8") as file:

    font_size = 120 if shorts else 40
    margin_v = 300 if shorts else 40

    resolution = ""
    if shorts:
      resolution = "PlayResX: 1080\nPlayResY: 1920"

    header = f"""[Script Info]
ScriptType: v4.00+
{resolution}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,6,0,2,50,50,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Text
"""

    file.write(header)

    for segment in segments:
      if shorts and segment.words:
        for word in segment.words:
          start = format_timestamp(word.start, ass=True)
          end = format_timestamp(word.end, ass=True)

          highlighted = (
            f"{{\\b1\\c&H0000FFFF&}}"
            f"{word.word.strip()}"
            f"{{\\b0\\c&H00FFFFFF&}}"
          )

          file.write(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{highlighted}\n")

      else:
        start = format_timestamp(segment.start, ass=True)
        end = format_timestamp(segment.end, ass=True)
        text = segment.text.strip().replace("\n", " ")

        file.write(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}\n")

def load_model(model_name):
  print(f"\nCargando modelo '{model_name}'...")
  model = WhisperModel(
    model_name,
    device="cpu",
    compute_type="int8"
  )
  print("Modelo listo")
  return model

def main():
  parser = argparse.ArgumentParser(
    description="Autosub - Generador automático de subtítulos"
  )

  parser.add_argument("input_file", help="Archivo de video o audio")

  parser.add_argument(
    "--model",
    choices=["tiny", "base", "small", "medium", "large-v3"],
    default="medium"
  )

  parser.add_argument("--language", default=None)

  parser.add_argument(
    "--format",
    choices=["srt", "ass"],
    default="srt"
  )

  parser.add_argument(
    "--long",
    action="store_true",
    help="Modo horizontal video largo (más palabras por línea, tamaño de fuente más pequeño)"
  )
  # parser.add_argument(
  #   "--max-words",
  #   type=int,
  #   default=4,
  #   help="Número máximo de palabras por línea (predeterminado: 4)"
  # )
  # parser.add_argument(
  #   "--max-chars",
  #   type=int,
  #   default=28,
  #   help="Número máximo de caracteres por línea (predeterminado: 28)"
  # )

  args = parser.parse_args()

  if not os.path.exists(args.input_file):
    print("El archivo no existe.")
    return

  model = load_model(args.model)

  print("Transcribiendo...")
  segments, _ = model.transcribe(
    args.input_file,
    language=args.language,
    word_timestamps=True
  )

  output_file = os.path.splitext(args.input_file)[0] + f".{args.format}"

  print("Generando subtítulos...")

  if args.format == "ass":
    generate_ass(segments, output_file, shorts=not args.long)
  else:
    generate_srt(segments, output_file, shorts=not args.long)

  print(f"\nSubtítulos generados: {output_file}")


if __name__ == "__main__":
  main()