<?php
final class Processor {
 public static function text(string $text, array $config): string {
  foreach ($config['remove_phrases'] as $phrase) {
   if ($phrase !== '') $text = str_replace($phrase, '', $text);
  }
  $text = trim(preg_replace('/\n(?:[ \t]*\n){2,}/u', "\n\n", $text));
  return implode("\n\n", array_filter([$text, trim($config['footer'])], fn($s) => $s !== ''));
 }
}
