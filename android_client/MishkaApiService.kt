package ru.mishka.kesson.data.remote

import okhttp3.MultipartBody
import okhttp3.RequestBody
import okhttp3.ResponseBody
import retrofit2.http.*
import ru.mishka.kesson.data.model.*

/**
 * Единый Retrofit-клиент ПК «МИШКА» для Android (API v5).
 * Все защищённые запросы передают заголовок `Authorization: Bearer <token>`.
 */
interface MishkaApiService {
    @GET("/api/v2/orders/{id}/lines")
    suspend fun orderLines(@Header("Authorization") bearer: String, @Path("id") id: String): Map<String, Any>

    @POST("/api/v2/orders/{id}/lines")
    suspend fun changeOrderLine(@Header("Authorization") bearer: String, @Path("id") id: String,
                                @Body line: Map<String, Any>): Map<String, Any>


    // ---- Bootstrap & Health ----
    @GET("/api/android/bootstrap")
    suspend fun bootstrap(
        @Header("Authorization") bearer: String? = null
    ): BootstrapResponse

    // ---- Авторизация (Brevo 6-значный OTP + сессии SQLite) ----
    @POST("/api/auth/send_email_code")
    suspend fun sendEmailOtp(@Body body: Map<String, String>): Map<String, Any>

    @POST("/api/auth/verify_email_code")
    suspend fun verifyEmailOtp(@Body body: Map<String, String>): AuthResponse

    @POST("/api/auth/login")
    suspend fun login(@Body body: Map<String, String>): AuthResponse

    @GET("/api/auth/me")
    suspend fun getMe(@Header("Authorization") bearer: String): AuthResponse

    @POST("/api/auth/logout")
    suspend fun logout(@Header("Authorization") bearer: String): Map<String, Any>

    @POST("/api/auth/request_password_reset")
    suspend fun requestPasswordReset(@Body body: Map<String, String>): Map<String, Any>

    @POST("/api/auth/confirm_password_reset")
    suspend fun confirmPasswordReset(@Body body: Map<String, String>): AuthResponse

    // ---- Каталог, расчёт УТ-435, доставка и КП PDF ----
    @GET("/api/config")
    suspend fun getConfig(
        @Header("Authorization") bearer: String? = null,
        @Query("version") version: Int? = null
    ): Map<String, Any>

    @POST("/api/calc_well")
    suspend fun calculateWell(@Body payload: Map<String, @JvmSuppressWildcards Any>): Map<String, Any>

    @POST("/api/calculate_delivery")
    suspend fun calculateDelivery(@Body payload: Map<String, @JvmSuppressWildcards Any>): Map<String, Any>

    @POST("/api/quote/pdf")
    suspend fun generateQuotePdf(@Body payload: Map<String, @JvmSuppressWildcards Any>): ResponseBody

    @GET("/api/drafts")
    suspend fun getDrafts(
        @Query("user_id") userId: String? = null,
        @Query("email") email: String? = null,
        @Query("phone") phone: String? = null
    ): DraftListResponse

    @POST("/api/drafts")
    suspend fun saveDraft(@Body payload: Map<String, @JvmSuppressWildcards Any>): Map<String, Any>

    @DELETE("/api/drafts/{draftId}")
    suspend fun deleteDraft(@Path("draftId") draftId: String): Map<String, Any>

    // ---- Заказы (admin и approved partner могут создавать заказы как клиенты!) ----
    @GET("/api/android/orders")
    suspend fun getOrders(@Header("Authorization") bearer: String): OrdersListResponse

    @POST("/api/android/create_order")
    suspend fun createOrder(
        @Header("Authorization") bearer: String,
        @Header("Idempotency-Key") idempotencyKey: String,
        @Body payload: Map<String, @JvmSuppressWildcards Any>
    ): CreateOrderResponse

    // ---- Склад: подтверждение, атомарная сборка, остатки ----
    @POST("/api/admin/confirm_warehouse")
    suspend fun confirmWarehouse(
        @Header("Authorization") bearer: String,
        @Body body: Map<String, String> // {"order_id": "..."}
    ): Map<String, Any>

    @POST("/api/admin/toggle_item")
    suspend fun toggleOrderItem(
        @Header("Authorization") bearer: String,
        @Body body: Map<String, @JvmSuppressWildcards Any> // {"order_id", "item_index", "is_collected"}
    ): Map<String, Any>

    @POST("/api/orders/{orderId}/pickup_collect_all")
    suspend fun collectAllOrderItems(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String
    ): Map<String, Any>

    @POST("/api/admin/update_order")
    suspend fun updateOrderStatus(
        @Header("Authorization") bearer: String,
        @Body body: Map<String, @JvmSuppressWildcards Any>
    ): Map<String, Any>

    @GET("/api/admin/stock")
    suspend fun getWarehouseStock(@Header("Authorization") bearer: String): StockListResponse

    // ---- Монтажная карточка (JSON + Excel + PDF + ссылка на скачивание) ----
    @GET("/api/v2/orders/{orderId}/mounting_card")
    suspend fun getMountingCard(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String
    ): MountingCardResponse

    @POST("/api/v2/orders/{orderId}/mounting_card")
    suspend fun updateMountingCard(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String,
        @Body body: MountingCardUpdateRequest
    ): MountingCardResponse

    @Streaming
    @GET("/api/v2/orders/{orderId}/mounting_card.xlsx")
    suspend fun downloadMountingCardExcel(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String,
        @Query("view") view: String = "admin"
    ): ResponseBody

    @Streaming
    @GET("/api/v2/orders/{orderId}/mounting_card.pdf")
    suspend fun downloadMountingCardPdf(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String,
        @Query("view") view: String = "admin"
    ): ResponseBody

    @POST("/api/v2/orders/{orderId}/mounting_card/download_link")
    suspend fun createMountingCardDownloadLink(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String,
        @Body body: DownloadLinkRequest
    ): DownloadLinkResponse

    // ---- Назначение бригадира, 5-этапный фотоотчёт и наличные ----
    @GET("/api/v2/admin/foremen")
    suspend fun getForemen(@Header("Authorization") bearer: String): ForemenListResponse

    @POST("/api/v2/orders/{orderId}/assign_foreman")
    suspend fun assignForeman(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String,
        @Body body: Map<String, String> // {"foreman_id": "..."}
    ): Map<String, Any>

    @GET("/api/v2/orders/{orderId}/photos")
    suspend fun getOrderPhotos(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String
    ): OrderPhotosResponse

    @Multipart
    @POST("/api/v2/media/upload")
    suspend fun uploadOrderPhoto(
        @Header("Authorization") bearer: String,
        @Part file: MultipartBody.Part,
        @Part("order_id") orderId: RequestBody,
        @Part("stage") stage: RequestBody,
        @Part("comment") comment: RequestBody
    ): MediaUploadResponse

    @POST("/api/v2/orders/{orderId}/cash_report")
    suspend fun submitCashReport(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String,
        @Body body: Map<String, @JvmSuppressWildcards Any> // {"amount": 15000, "comment": "..."}
    ): Map<String, Any>

    @POST("/api/v2/orders/{orderId}/cash_report/{reportId}/confirm")
    suspend fun confirmCashReport(
        @Header("Authorization") bearer: String,
        @Path("orderId") orderId: String,
        @Path("reportId") reportId: String
    ): Map<String, Any>

    // ---- Модерация B2B-партнёров & Доступы TG ID (только admin) ----
    @GET("/api/v2/admin/partners")
    suspend fun getPartners(
        @Header("Authorization") bearer: String,
        @Query("status") status: String? = null
    ): PartnersListResponse

    @POST("/api/v2/admin/partners/{userId}/approve")
    suspend fun approvePartner(
        @Header("Authorization") bearer: String,
        @Path("userId") userId: String
    ): Map<String, Any>

    @POST("/api/v2/admin/partners/{userId}/reject")
    suspend fun rejectPartner(
        @Header("Authorization") bearer: String,
        @Path("userId") userId: String,
        @Body body: Map<String, String>
    ): Map<String, Any>

    @GET("/api/v2/admin/env_roles")
    suspend fun getEnvRoles(@Header("Authorization") bearer: String): Map<String, Any>

    // ---- Android FCM Push ----
    @POST("/api/android/register_device")
    suspend fun registerFcmDevice(
        @Header("Authorization") bearer: String,
        @Body body: Map<String, String> // {"token": "<fcm>", "platform": "android", "email": "..."}
    ): Map<String, Any>
}
