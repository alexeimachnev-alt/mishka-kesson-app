package ru.mishka.kesson.ui.navigation

import ru.mishka.kesson.data.model.MishkaRole
import ru.mishka.kesson.data.model.UserProfileDto

/**
 * Конфигурация нижних вкладок Android-приложения по роли пользователя.
 * - ADMIN получает полный набор владельца: новый заказ, заказы/карточки,
 *   очередь и остатки склада, монтажи и модерацию партнёров.
 * - WAREHOUSE видит только сборку и остатки (без цен и финансов).
 * - FOREMAN видит только назначенные монтажные карточки, фотоотчёт и фиксацию наличных.
 * - PARTNER видит конфигуратор, свои заказы и черновики/КП.
 */
data class NavTabItem(
    val route: String,
    val titleRu: String,
    val iconName: String
)

object MishkaRoleNavigation {
    const val ROUTE_CONFIGURATOR = "configurator"
    const val ROUTE_MY_ORDERS = "my_orders"
    const val ROUTE_DRAFTS_KP = "drafts_kp"
    const val ROUTE_WAREHOUSE_QUEUE = "warehouse_queue"
    const val ROUTE_WAREHOUSE_STOCK = "warehouse_stock"
    const val ROUTE_FOREMAN_JOBS = "foreman_jobs"
    const val ROUTE_ADMIN_CARDS = "admin_cards"
    const val ROUTE_ADMIN_PARTNERS = "admin_partners"
    const val ROUTE_PENDING_APPROVAL = "pending_approval"

    fun tabsFor(user: UserProfileDto): List<NavTabItem> {
        return when (user.roleEnum) {
            MishkaRole.ADMIN -> listOf(
                NavTabItem(ROUTE_CONFIGURATOR, "Новый заказ", "add_shopping_cart"),
                NavTabItem(ROUTE_ADMIN_CARDS, "Карточки", "assignment"),
                NavTabItem(ROUTE_WAREHOUSE_QUEUE, "Сборка", "checklist"),
                NavTabItem(ROUTE_WAREHOUSE_STOCK, "Склад", "inventory_2"),
                NavTabItem(ROUTE_FOREMAN_JOBS, "Монтажи", "engineering"),
                NavTabItem(ROUTE_ADMIN_PARTNERS, "Партнёры", "verified_user")
            )
            MishkaRole.WAREHOUSE -> listOf(
                NavTabItem(ROUTE_WAREHOUSE_QUEUE, "Сборка", "checklist"),
                NavTabItem(ROUTE_WAREHOUSE_STOCK, "Остатки", "inventory_2")
            )
            MishkaRole.FOREMAN -> listOf(
                NavTabItem(ROUTE_FOREMAN_JOBS, "Мои монтажи", "engineering")
            )
            MishkaRole.PARTNER -> {
                if (!user.isApproved) {
                    listOf(NavTabItem(ROUTE_PENDING_APPROVAL, "Статус заявки", "hourglass_top"))
                } else {
                    listOf(
                        NavTabItem(ROUTE_CONFIGURATOR, "Конфигуратор", "tune"),
                        NavTabItem(ROUTE_MY_ORDERS, "Мои заказы", "receipt_long"),
                        NavTabItem(ROUTE_DRAFTS_KP, "КП и черновики", "description")
                    )
                }
            }
        }
    }

    fun startRouteFor(user: UserProfileDto): String = tabsFor(user).first().route
}
