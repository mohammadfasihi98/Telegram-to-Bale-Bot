<?php
final class Http {
 public function __construct(private string $base) {}
 public function call(string $method, array $data = []): mixed {
  $ch = curl_init($this->base . '/' . $method);
  curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_POSTFIELDS => $data, CURLOPT_RETURNTRANSFER => true, CURLOPT_CONNECTTIMEOUT => 15, CURLOPT_TIMEOUT => 240]);
  try {
   $raw = curl_exec($ch);
   $status = curl_getinfo($ch, CURLINFO_HTTP_CODE);
   if ($raw === false) throw new RuntimeException("Network failure: $method");
   $json = json_decode($raw, true);
   if ($status >= 400 || !($json['ok'] ?? false)) throw new RuntimeException("API failure: $method HTTP $status");
   return $json['result'] ?? null;
  } finally { curl_close($ch); }
 }
}
