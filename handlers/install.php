<?php
// install.php - вызывается автоматически при установке приложения

// Включаем отображение ошибок для отладки
ini_set('display_errors', 1);
error_reporting(E_ALL);

// Логируем всё, что приходит от Битрикс24
$logData = date('Y-m-d H:i:s') . " - INSTALL: " . file_get_contents('php://input') . PHP_EOL;
file_put_contents(__DIR__.'/install_log.txt', $logData, FILE_APPEND);

// Получаем данные от Битрикс24
$data = json_decode(file_get_contents('php://input'), true);

// Проверяем, что это действительно запрос от Битрикс24
if (isset($data['auth'])) {
    // Сохраняем токены! Это самое важное.
    $tokens = [
        'access_token' => $data['auth']['access_token'],
        'refresh_token' => $data['auth']['refresh_token'],
        'client_endpoint' => $data['auth']['client_endpoint'],
        'member_id' => $data['auth']['member_id'],
        'expires_in' => $data['auth']['expires_in'],
        'created_at' => time()
    ];

    // Сохраняем в файл (в реальном проекте лучше в БД)
    file_put_contents(__DIR__.'/tokens.json', json_encode($tokens, JSON_PRETTY_PRINT));

    // Дополнительно: подписываемся на события открытых линий
    subscribeToOpenlineEvents($tokens);
}

// Отвечаем Битрикс24, что установка прошла успешно
echo 'OK';

// Функция для подписки на события
function subscribeToOpenlineEvents($tokens) {
    $url = $tokens['client_endpoint'] . 'event.bind.json';

    $params = [
        'event' => 'ONIMOPENLINEMESSAGEADD',
        'handler' => 'https://ВАШ-ДОМЕН.ru/handler.php', // замените на ваш домен
        'auth' => $tokens['access_token']
    ];

    $ch = curl_init($url);
    curl_setopt($ch, CURLOPT_POST, true);
    curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($params));
    curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/json']);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    $result = curl_exec($ch);
    curl_close($ch);

    file_put_contents(__DIR__.'/subscribe_log.txt', date('Y-m-d H:i:s') . " - " . $result . PHP_EOL, FILE_APPEND);
}