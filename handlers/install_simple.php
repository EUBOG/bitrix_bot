<?php
// install_simple.php - максимально простой для отладки

// Записываем ВСЁ, что пришло
$log = "=== " . date('Y-m-d H:i:s') . " ===\n";
$log .= "GET: " . print_r($_GET, true) . "\n";
$log .= "POST: " . print_r($_POST, true) . "\n";
$log .= "RAW: " . file_get_contents('php://input') . "\n";
$log .= "====================\n\n";

file_put_contents(__DIR__ . '/simple_log.txt', $log, FILE_APPEND);

// Пробуем найти токен
if (isset($_GET['AUTH_ID'])) {
    file_put_contents(__DIR__ . '/tokens.json', json_encode(['access_token' => $_GET['AUTH_ID']]));
}

echo 'OK';