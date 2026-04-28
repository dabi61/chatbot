package com.datingassistant.benchmark

import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.recyclerview.widget.RecyclerView
import com.datingassistant.benchmark.core.BenchmarkCaseResult
import com.datingassistant.benchmark.databinding.ItemCaseResultBinding

class BenchmarkCaseAdapter : RecyclerView.Adapter<BenchmarkCaseAdapter.ViewHolder>() {
    private val items = mutableListOf<BenchmarkCaseResult>()

    fun submitList(results: List<BenchmarkCaseResult>) {
        items.clear()
        items.addAll(results)
        notifyDataSetChanged()
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val binding = ItemCaseResultBinding.inflate(LayoutInflater.from(parent.context), parent, false)
        return ViewHolder(binding)
    }

    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        holder.bind(items[position])
    }

    override fun getItemCount(): Int = items.size

    class ViewHolder(
        private val binding: ItemCaseResultBinding,
    ) : RecyclerView.ViewHolder(binding.root) {
        fun bind(item: BenchmarkCaseResult) {
            binding.titleText.text = "${item.caseCategory} • ${item.runtimeMode}"
            binding.metaText.text = "parse_pass=${item.parsePass} | fallback=${item.replyOnlyFallbackUsed} | controlled_error=${item.controlledError}"
            binding.metricsText.text = "first_token=${item.firstTokenLatencyMs} ms | end_to_end=${item.endToEndLatencyMs} ms | stage=${item.stageUsed}"
            binding.replyPreviewText.text = "reply: ${item.replyPreview.ifBlank { "(none)" }}\nnotes: ${item.notes}"
        }
    }
}
