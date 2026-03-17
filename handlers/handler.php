<?php
// handler.php - принимает события от приложения Битрикс24

// Читаем входящие данные от Битрикс24
$data = json_decode(file_get_contents('php://input'), true);

// Логируем для отладки (потом можно посмотреть ошибки)
file_put_contents(__DIR__.'/log.txt', date('Y-m-d H:i:s').' - '.json_encode($data).PHP_EOL, FILE_APPEND);

// Проверяем, что это событие от Битрикс24
if (isset($data['event'])) {

    // Определяем, какое событие пришло
    if ($data['event'] == 'ONIMOPENLINEMESSAGEADD') {
        $messageData = $data['data']['DATA'][0];
        $chatId = $messageData['chat']['id'];  // Это ID чата в Битрикс24
        $messageText = $messageData['message']['text'];

        // По этому chat_id вы находите telegram_chat_id из вашей БД
        $telegramChatId = getTelegramChatByBitrixChat($chatId);

        if ($telegramChatId) {
            // Отправляем в Python-бот
            sendToPythonBot($telegramChatId, $messageText);
        }
    }
}

// Всегда отвечаем OK, чтобы Битрикс24 не думал, что ошибка
echo 'OK';