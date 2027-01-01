<?php
interface Source {
 public function poll(int $offset): array;
 public function initialize(bool $drop): void;
 public function download(array $file): string;
}
interface Destination {
 public function publish(array $post, string $text, Source $source): void;
}
