# Гайд по интеграции iOS (Swift) и Android (Kotlin) с бэкендом ПК «МИШКА» (API v4)

Все существующие маршруты (`/api/auth/*`, `/api/ios/orders`, `/api/ios/create_order`, `/api/admin/toggle_item`, `/api/admin/remove_item`, `/api/admin/update_order`, `/api/admin/staff*`, `/api/ios/register_device`, `/health`) сохранены без изменений.

Ниже — готовые модели и методы для подключения новых функций **v3/v4**:
1. **Сквозная привязка `Telegram ↔ iOS / Android`** (единые скидки, черновики и заказы).
2. **Кэширование каталога по `catalog_version` и отображение складских остатков (`stock_map`)**.
3. **Генерация КП в PDF с наценкой монтажника (`POST /api/quote/pdf`)**.
4. **Облачные черновики смет (`GET/POST/DELETE /api/drafts`)**.
5. **QR-код заказа для самовывоза со склада (`pickupQrURL` / `pickupPayload`)**.

---

## 1. Обзор новых и обновлённых эндпоинтов

| Метод | Путь | Назначение |
| :--- | :--- | :--- |
| `GET` | `/api/config?user_id=...&email=...&version=N` | Возвращает `catalog_version`, `stock_map`, `linked`, `personal_modifier`, `cat_modifiers` и `config`. Если `version == catalog_version`, возвращает `not_modified: true` (экономия LTE-трафика). |
| `POST` | `/api/auth/telegram_link/create` | Создаёт одноразовый код и `deep_link` (`https://t.me/<bot>?start=link_<CODE>`) для привязки Telegram к мобильному профилю. |
| `GET` | `/api/auth/telegram_link/status` | Проверяет статус привязки (`linked.telegram_ids`, `linked.emails`, `linked.phones`) и актуальную скидку. |
| `POST` | `/api/quote/pdf` | Генерирует PDF-КП для конечного клиента с наценкой монтажника (`margin_mode`: `"none"` / `"percent"` / `"fixed"`). |
| `GET/POST` | `/api/drafts` | Список и сохранение облачных черновиков смет (общих для iOS, Android и Telegram). |
| `DELETE` | `/api/drafts/<draft_id>` | Удаление черновика. |
| `GET` | `/api/orders/<order_id>/qr.svg` | Векторный QR-код заказа для самовывоза со склада. |
| `GET` | `/api/orders/<order_id>/pickup_card` | Карточка заказа при сканировании QR-кода на складе. |

---

## 2. Готовый код для iOS (Swift / SwiftUI)

### Модели данных (`MishkaV4Models.swift`)

```swift
import Foundation

// MARK: - Привязка Telegram
struct TelegramLinkCreateResponse: Codable {
    let status: String
    let code: String?
    let deepLink: String?
    let expiresIn: Int?
    let message: String?

    enum CodingKeys: String, CodingKey {
        case status, code, message
        case deepLink = "deep_link"
        case expiresIn = "expires_in"
    }
}

struct LinkedIdentities: Codable {
    let telegramIds: [String]
    let userIds: [String]
    let emails: [String]
    let phones: [String]

    enum CodingKeys: String, CodingKey {
        case emails, phones
        case telegramIds = "telegram_ids"
        case userIds = "user_ids"
    }
}

struct TelegramLinkStatusResponse: Codable {
    let status: String
    let linked: LinkedIdentities?
    let personalModifier: Double?
    let catModifiers: [String: Double]?

    enum CodingKeys: String, CodingKey {
        case status, linked
        case personalModifier = "personal_modifier"
        case catModifiers = "cat_modifiers"
    }
}

// MARK: - Остатки склада (из /api/config -> stock_map)
struct StockItemInfo: Codable {
    let stockQty: Double
    let reservedQty: Double
    let availableQty: Double
    let minStock: Double
    let tracked: Bool

    enum CodingKeys: String, CodingKey {
        case tracked
        case stockQty = "stock_qty"
        case reservedQty = "reserved_qty"
        case availableQty = "available_qty"
        case minStock = "min_stock"
    }
}

// MARK: - Облачные черновики смет
struct ClientDraft: Codable, Identifiable {
    var id: String { draftId }
    let draftId: String
    let title: String
    let updatedAt: String
    let totalSum: Double
    let itemsCount: Int

    enum CodingKeys: String, CodingKey {
        case title
        case draftId = "draft_id"
        case updatedAt = "updated_at"
        case totalSum = "total_sum"
        case itemsCount = "items_count"
    }
}

struct DraftsListResponse: Codable {
    let status: String
    let drafts: [ClientDraft]?
}
```

### Методы сетевого клиента (`MishkaAPIClient+V4.swift`)

```swift
import UIKit

extension MishkaAPIClient {
    /// 1. Запросить deep-link и открыть Telegram для привязки аккаунта
    func linkTelegramAccount(bearerToken: String) async throws -> TelegramLinkCreateResponse {
        var req = URLRequest(url: baseURL.appendingPathComponent("/api/auth/telegram_link/create"))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.setValue("Bearer \(bearerToken)", forHTTPHeaderField: "Authorization")
        req.httpBody = Data("{}".utf8)

        let (data, _) = try await URLSession.shared.data(for: req)
        let decoded = try JSONDecoder().decode(TelegramLinkCreateResponse.self, from: data)
        if let link = decoded.deepLink, let url = URL(string: link) {
            await MainActor.run {
                UIApplication.shared.open(url)
            }
        }
        return decoded
    }

    /// 2. Скачать коммерческое предложение в PDF с маржой монтажника
    func downloadQuotePDF(payload: [String: Any]) async throws -> URL {
        var req = URLRequest(url: baseURL.appendingPathComponent("/api/quote/pdf"))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try JSONSerialization.data(withJSONObject: payload)

        let (data, _) = try await URLSession.shared.data(for: req)
        let tmpURL = FileManager.default.temporaryDirectory.appendingPathComponent("KP_Mishka.pdf")
        try data.write(to: tmpURL)
        return tmpURL
    }
}
```

*(Примечание: в existing модели `OrderDTO` можно добавить опциональные поля `let pickupQrURL: String?` и `let pickupPayload: String?` — бэкенд уже отдаёт их в `/api/ios/orders`.)*

---

## 3. Готовый код для Android (Kotlin / Retrofit / Jetpack Compose)

### Модели данных (`MishkaV4Models.kt`)

```kotlin
package ru.mishka.kesson.data.model

import com.google.gson.annotations.SerializedName

data class TelegramLinkCreateResponse(
    val status: String,
    val code: String?,
    @SerializedName("deep_link") val deepLink: String?,
    @SerializedName("expires_in") val expiresIn: Int?,
    val message: String?
)

data class LinkedIdentities(
    @SerializedName("telegram_ids") val telegramIds: List<String> = emptyList(),
    @SerializedName("user_ids") val userIds: List<String> = emptyList(),
    val emails: List<String> = emptyList(),
    val phones: List<String> = emptyList()
)

data class TelegramLinkStatusResponse(
    val status: String,
    val linked: LinkedIdentities?,
    @SerializedName("personal_modifier") val personalModifier: Double?,
    @SerializedName("cat_modifiers") val catModifiers: Map<String, Double>?
)

data class StockItemInfo(
    @SerializedName("stock_qty") val stockQty: Double,
    @SerializedName("reserved_qty") val reservedQty: Double,
    @SerializedName("available_qty") val availableQty: Double,
    @SerializedName("min_stock") val minStock: Double,
    val tracked: Boolean
)

data class ClientDraft(
    @SerializedName("draft_id") val draftId: String,
    val title: String,
    @SerializedName("updated_at") val updatedAt: String,
    @SerializedName("total_sum") val totalSum: Double,
    @SerializedName("items_count") val itemsCount: Int
)
```

### Retrofit-интерфейс и запуск Telegram deep-link (`MishkaV4Api.kt`)

```kotlin
package ru.mishka.kesson.data.api

import android.content.Context
import android.content.Intent
import android.net.Uri
import okhttp3.ResponseBody
import retrofit2.http.*
import ru.mishka.kesson.data.model.*

interface MishkaV4Api {
    @POST("/api/auth/telegram_link/create")
    suspend fun createTelegramLink(
        @Header("Authorization") bearer: String,
        @Body body: Map<String, String> = emptyMap()
    ): TelegramLinkCreateResponse

    @GET("/api/auth/telegram_link/status")
    suspend fun getTelegramLinkStatus(
        @Header("Authorization") bearer: String
    ): TelegramLinkStatusResponse

    @POST("/api/quote/pdf")
    suspend fun downloadQuotePdf(
        @Body payload: Map<String, @JvmSuppressWildcards Any>
    ): ResponseBody

    @GET("/api/drafts")
    suspend fun getDrafts(
        @Header("Authorization") bearer: String
    ): Map<String, Any>
}

fun openTelegramLinkIntent(context: Context, deepLink: String) {
    val intent = Intent(Intent.ACTION_VIEW, Uri.parse(deepLink)).apply {
        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    }
    context.startActivity(intent)
}
```
