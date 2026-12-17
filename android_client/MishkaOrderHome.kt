package ru.mishka.kesson.ui.order

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

enum class MishkaOrderEntry(val title: String, val description: String) {
    MATERIALS("Материалы", "Трубы, насосы и комплектующие"),
    ASSEMBLY("Готовые сборки", "Кессон с ЧП, кессон с гидробаком, скважинный адаптер"),
    WORKS("Монтажные работы", "Выбрать работы и объём"),
    PROJECT("Материалы + монтаж", "Собрать заказ на весь объект")
}

/** Entry screen for the existing order route after the host app has checked access. */
@Composable
fun MishkaOrderHome(
    cartItemCount: Int,
    onSearch: () -> Unit,
    onSelect: (MishkaOrderEntry) -> Unit,
    onOpenCart: () -> Unit,
    modifier: Modifier = Modifier
) {
    Column(
        modifier = modifier
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF132849))) {
            Column(
                modifier = Modifier.fillMaxWidth().padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text("ПК «МИШКА»", color = Color(0xFFC4D4F2), style = MaterialTheme.typography.labelLarge)
                Text("Что нужно на объект?", color = Color.White, style = MaterialTheme.typography.headlineMedium)
                Text("Материалы, сборки и монтаж в одном заказе.", color = Color(0xFFD9E5F7))
                OutlinedButton(
                    onClick = onSearch,
                    modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                    contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp)
                ) {
                    Text("Найти материал", color = Color.White)
                }
                if (cartItemCount > 0) {
                    TextButton(
                        onClick = onOpenCart,
                        modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)
                    ) {
                        Text("Продолжить заказ · $cartItemCount", color = Color.White)
                    }
                }
            }
        }
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            if (maxWidth < 280.dp) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    MishkaOrderEntry.values().asList().forEach { entry ->
                        OrderEntryCard(entry, onSelect, Modifier.fillMaxWidth())
                    }
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    MishkaOrderEntry.values().asList().chunked(2).forEach { pair ->
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            pair.forEach { entry ->
                                OrderEntryCard(entry, onSelect, Modifier.weight(1f))
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun OrderEntryCard(
    entry: MishkaOrderEntry,
    onSelect: (MishkaOrderEntry) -> Unit,
    modifier: Modifier
) {
    Card(
        onClick = { onSelect(entry) },
        modifier = modifier.heightIn(min = 104.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)
    ) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Text(entry.title, style = MaterialTheme.typography.titleMedium)
            Text(entry.description, style = MaterialTheme.typography.bodyMedium)
        }
    }
}
