package ru.mishka.kesson.data.model

import com.google.gson.annotations.SerializedName

// =============================================================================
// 1. РОЛИ И ПРАВА (4 РОЛИ: admin, warehouse, foreman, partner)
// =============================================================================
enum class MishkaRole(val wireValue: String) {
    ADMIN("admin"),
    WAREHOUSE("warehouse"),
    FOREMAN("foreman"),
    PARTNER("partner");

    companion object {
        fun fromWire(raw: String?): MishkaRole = when (raw?.trim()?.lowercase()) {
            "admin", "owner" -> ADMIN
            "warehouse" -> WAREHOUSE
            "foreman" -> FOREMAN
            else -> PARTNER
        }
    }
}

data class UserProfileDto(
    val id: String = "",
    val email: String = "",
    val phone: String = "",
    val name: String = "",
    val company: String = "",
    val role: String = "partner",
    val approvalStatus: String = "approved",
    val isApproved: Boolean = true,
    val token: String? = null,
    val personalDiscount: Double = 0.0,
    val canCreateClientOrder: Boolean = false,
    val canManageOrders: Boolean = false,
    val canManageFinances: Boolean = false,
    val canViewMountingCards: Boolean = false,
    val canManageAdmin: Boolean = false
) {
    val roleEnum: MishkaRole get() = MishkaRole.fromWire(role)
}

data class AuthResponse(
    val status: String,
    val data: UserProfileDto? = null,
    val message: String? = null,
    @SerializedName("pending_approval") val pendingApproval: Boolean? = null
)

data class BootstrapFeaturesDto(
    val roles: List<String> = emptyList(),
    @SerializedName("admin_can_order_as_client") val adminCanOrderAsClient: Boolean = true,
    @SerializedName("mounting_card_excel") val mountingCardExcel: Boolean = true,
    @SerializedName("mounting_card_pdf") val mountingCardPdf: Boolean = true,
    @SerializedName("photo_report_stages") val photoReportStages: Int = 5,
    @SerializedName("cash_report_flow") val cashReportFlow: Boolean = true,
    @SerializedName("idempotency_key") val idempotencyKey: Boolean = true,
    @SerializedName("brevo_email_otp_digits") val brevoEmailOtpDigits: Int = 6,
    val theme: String = "apple_tesla_dark"
)

data class BootstrapResponse(
    val status: String,
    @SerializedName("api_version") val apiVersion: Int = 5,
    @SerializedName("asset_version") val assetVersion: String = "",
    @SerializedName("bundle_spec_revision") val bundleSpecRevision: String = "",
    @SerializedName("catalog_version") val catalogVersion: Int = 1,
    val actor: UserProfileDto? = null,
    val features: BootstrapFeaturesDto? = null
)

// =============================================================================
// 2. ЗАКАЗЫ И СБОРКА НА СКЛАДЕ (С РОЛЕВОЙ ИЗОЛЯЦИЕЙ НА СЕРВЕРЕ)
// =============================================================================
data class OrderItemDto(
    val itemKey: String = "",
    val name: String = "",
    val qty: Double = 1.0,
    val unit: String = "шт",
    val price: Double? = null, // Отсутствует для warehouse и foreman
    val isCollected: Boolean = false,
    val isWork: Boolean = false,
    val category: String = "goods",
    val providedBy: String = "warehouse"
)

data class OrderDto(
    val id: String = "",
    val clientName: String = "",
    val email: String = "",
    val phone: String = "",
    val customerPhone: String = "",
    val deliveryType: String = "",
    val deliveryInfo: String = "",
    val status: String = "in_assembly",
    val internalStatus: String = "active",
    val cancelReason: String? = null,
    val yandexNavURL: String = "",
    val deliveryAddress: String? = null,
    val deliveryLat: Double? = null,
    val deliveryLon: Double? = null,
    val deliveryDistanceKm: Double? = null,
    val items: List<OrderItemDto> = emptyList(),
    val hasGoods: Boolean = true,
    val hasWorks: Boolean = false,
    val isCombined: Boolean = false,
    val warehouseConfirmed: Boolean = false,
    val assignedForemanId: String = "",
    val assignedForemanName: String = "",
    val pickupQrURL: String? = null,
    val pickupPayload: String? = null,
    // Финансовые поля (для warehouse отсутствуют на сервере)
    val totalSum: Double? = null,
    val paidConfirmed: Double? = null,
    val remainingToCollect: Double? = null,
    val paymentMethod: String? = null,
    val isCashless: Boolean? = null,
    val amountToCollectText: String? = null,
    val amountToOfficeText: String? = null,
    val paymentInstruction: String? = null,
    val goodsSubtotal: Double? = null,
    val worksSubtotal: Double? = null
)

data class OrdersListResponse(
    val status: String,
    val data: List<OrderDto> = emptyList(),
    val message: String? = null
)

data class CreateOrderResponse(
    val status: String,
    @SerializedName("order_id") val orderId: String? = null,
    val total: Double? = null,
    val message: String? = null
)

// =============================================================================
// 3. МОНТАЖНАЯ КАРТОЧКА (ОТДЕЛЬНО МАТЕРИАЛЫ / ОТДЕЛЬНО РАБОТЫ + EXCEL / PDF)
// =============================================================================
data class MountingMaterialRow(
    val name: String = "",
    val unit: String = "шт.",
    val qty: Double = 0.0,
    val price: Double? = null, // Только для admin
    @SerializedName("provided_by") val providedBy: String = "Склад «МИШКА»"
)

data class MountingWorkRow(
    val name: String = "",
    val unit: String = "усл.",
    val qty: Double = 0.0,
    val price: Double? = null, // Только для admin
    val note: String = ""
)

data class AssemblyItemDto(
    val index: Int = 0,
    @SerializedName("item_key") val itemKey: String = "",
    val name: String = "",
    val qty: Double = 1.0,
    val unit: String = "шт",
    @SerializedName("is_collected") val isCollected: Boolean = false
)

data class CashReportDto(
    @SerializedName("report_id") val reportId: String = "",
    val amount: Double = 0.0,
    val comment: String = "",
    @SerializedName("reported_by") val reportedBy: String = "",
    @SerializedName("created_at") val createdAt: String = "",
    val status: String = "pending_confirmation",
    @SerializedName("confirmed_at") val confirmedAt: String? = null,
    @SerializedName("confirmed_by") val confirmedBy: String? = null
)

data class MountingCardDto(
    @SerializedName("order_number") val orderNumber: String = "",
    @SerializedName("mounting_date") val mountingDate: String = "",
    val address: String = "",
    @SerializedName("client_name") val clientName: String = "",
    @SerializedName("client_phone") val clientPhone: String = "",
    @SerializedName("partner_name") val partnerName: String = "",
    @SerializedName("partner_phone") val partnerPhone: String = "",
    @SerializedName("foreman_note") val foremanNote: String = "",
    @SerializedName("assigned_foreman_id") val assignedForemanId: String = "",
    @SerializedName("assigned_foreman_name") val assignedForemanName: String = "",
    @SerializedName("payment_method") val paymentMethod: String = "Наличные",
    @SerializedName("is_cashless") val isCashless: Boolean = false,
    val prepayment: Double = 0.0,
    @SerializedName("total_sum") val totalSum: Double = 0.0,
    @SerializedName("materials_sum") val materialsSum: Double? = null,
    @SerializedName("works_sum") val worksSum: Double? = null,
    @SerializedName("foreman_salary") val foremanSalary: Double? = null,
    @SerializedName("to_office_manual") val toOfficeManual: Double? = null,
    @SerializedName("to_collect") val toCollect: Double = 0.0,
    @SerializedName("to_collect_text") val toCollectText: String = "",
    @SerializedName("to_office_text") val toOfficeText: String = "",
    @SerializedName("warehouse_confirmed") val warehouseConfirmed: Boolean = false,
    @SerializedName("order_status") val orderStatus: String = "active",
    val materials: List<MountingMaterialRow> = emptyList(),
    val works: List<MountingWorkRow> = emptyList(),
    @SerializedName("assembly_items") val assemblyItems: List<AssemblyItemDto> = emptyList(),
    @SerializedName("cash_reports") val cashReports: List<CashReportDto> = emptyList()
)

data class MountingCardResponse(
    val status: String,
    val data: MountingCardDto? = null,
    val message: String? = null
)

data class MountingCardUpdateRequest(
    @SerializedName("payment_method") val paymentMethod: String? = null,
    val prepayment: Double? = null,
    @SerializedName("foreman_salary") val foremanSalary: Double? = null,
    @SerializedName("to_office_manual") val toOfficeManual: Double? = null,
    @SerializedName("client_name") val clientName: String? = null,
    @SerializedName("client_phone") val clientPhone: String? = null,
    val address: String? = null,
    @SerializedName("mounting_date") val mountingDate: String? = null
)

data class DownloadLinkRequest(
    val format: String = "pdf", // "xlsx" или "pdf"
    val view: String = "admin"  // "admin" или "foreman"
)

data class DownloadLinkResponse(
    val status: String,
    val token: String = "",
    val path: String = "",
    val url: String = "",
    val filename: String = "",
    val message: String? = null
)

// =============================================================================
// 4. МЕДИА / 5-ЭТАПНЫЙ ФОТООТЧЁТ, БРИГАДИРЫ, ПАРТНЁРЫ И СКЛАД
// =============================================================================
enum class PhotoReportStage(val key: String, val titleRu: String) {
    STAGE_1("stage_1", "1. До начала работ"),
    STAGE_2("stage_2", "2. Подготовка объекта"),
    STAGE_3("stage_3", "3. Установка кессона"),
    STAGE_4("stage_4", "4. Монтаж оборудования и подключение"),
    STAGE_5("stage_5", "5. Готовый результат")
}

data class MediaFileDto(
    @SerializedName("media_id") val mediaId: String = "",
    val url: String = "",
    val filename: String = "",
    @SerializedName("mime_type") val mimeType: String = "",
    @SerializedName("size_bytes") val sizeBytes: Long = 0,
    @SerializedName("uploaded_by") val uploadedBy: String = "",
    val stage: String = "",
    val comment: String = "",
    @SerializedName("created_at") val createdAt: String = ""
)

data class MediaUploadResponse(val status: String, val data: MediaFileDto? = null, val message: String? = null)
data class OrderPhotosResponse(val status: String, val data: List<MediaFileDto> = emptyList())

data class ForemanDto(
    val id: String = "",
    val name: String = "",
    val email: String = "",
    val phone: String = "",
    val source: String = "env"
)

data class ForemenListResponse(val status: String, val data: List<ForemanDto> = emptyList())

data class PartnerModerationDto(
    val id: String = "",
    val email: String = "",
    val name: String = "",
    val company: String = "",
    val phone: String = "",
    val approvalStatus: String = "pending",
    val registeredAt: String = "",
    val isActive: Boolean = true,
    val rejectionReason: String = ""
)

data class PartnersListResponse(val status: String, val data: List<PartnerModerationDto> = emptyList())

data class StockItemDto(
    val sku: String = "",
    val name: String = "",
    @SerializedName("stock_qty") val stockQty: Int = 0,
    @SerializedName("reserved_qty") val reservedQty: Int = 0,
    @SerializedName("available_qty") val availableQty: Int = 0,
    @SerializedName("min_stock") val minStock: Int = 0
)

data class StockListResponse(val status: String, val items: List<StockItemDto> = emptyList())

data class DraftItemDto(
    @SerializedName("draft_id") val draftId: String,
    val title: String,
    @SerializedName("updated_at") val updatedAt: String,
    @SerializedName("total_sum") val totalSum: Double,
    @SerializedName("items_count") val itemsCount: Int,
    val state: Map<String, Any> = emptyMap()
)

data class DraftListResponse(val status: String, val drafts: List<DraftItemDto> = emptyList())
