package ru.mishka.kesson.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/**
 * Единая дизайн-система ПК «МИШКА» для Android (Jetpack Compose) —
 * 1-в-1 повторяет Dark-First эстетику Apple × Tesla из Telegram Mini App.
 */
object MishkaColors {
    val Canvas = Color(0xFF090A0D)
    val Surface = Color(0xFF14161B)
    val SurfaceElevated = Color(0xFF1C1F26)
    val Border = Color(0x14FFFFFF)        // rgba(255,255,255,0.08)
    val BorderStrong = Color(0x24FFFFFF)  // rgba(255,255,255,0.14)

    val Accent = Color(0xFF0A84FF)
    val AccentPressed = Color(0xFF0071E3)

    val TextPrimary = Color(0xFFF5F5F7)
    val TextSecondary = Color(0xFF98989F)
    val TextMuted = Color(0xFF636366)

    val Success = Color(0xFF30D158)
    val Warning = Color(0xFFFF9F0A)
    val Danger = Color(0xFFFF453A)
}

private val MishkaDarkScheme = darkColorScheme(
    primary = MishkaColors.Accent,
    onPrimary = Color.White,
    background = MishkaColors.Canvas,
    onBackground = MishkaColors.TextPrimary,
    surface = MishkaColors.Surface,
    onSurface = MishkaColors.TextPrimary,
    surfaceVariant = MishkaColors.SurfaceElevated,
    onSurfaceVariant = MishkaColors.TextSecondary,
    outline = MishkaColors.Border,
    error = MishkaColors.Danger,
    onError = Color.White
)

/** Стиль для всех цен, сумм, метров и счётчиков (tabular numerals — цифры не «прыгают»). */
val TabularNumberStyle = TextStyle(
    fontWeight = FontWeight.SemiBold,
    fontFeatureSettings = "tnum",
    color = MishkaColors.TextPrimary
)

val MishkaTypography = Typography(
    headlineSmall = TextStyle(
        fontSize = 22.sp,
        fontWeight = FontWeight.Bold,
        letterSpacing = (-0.4).sp,
        color = MishkaColors.TextPrimary
    ),
    titleMedium = TextStyle(
        fontSize = 17.sp,
        fontWeight = FontWeight.SemiBold,
        letterSpacing = (-0.3).sp,
        color = MishkaColors.TextPrimary
    ),
    bodyMedium = TextStyle(
        fontSize = 15.sp,
        fontWeight = FontWeight.Normal,
        color = MishkaColors.TextPrimary
    ),
    labelMedium = TextStyle(
        fontSize = 12.sp,
        fontWeight = FontWeight.SemiBold,
        color = MishkaColors.TextSecondary
    )
)

@Composable
fun MishkaTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = MishkaDarkScheme,
        typography = MishkaTypography,
        content = content
    )
}
