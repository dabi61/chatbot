package com.datingassistant.benchmark

import com.datingassistant.benchmark.core.BenchmarkPackLoader
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.File

class BenchmarkPackLoaderTest {
    private val json = Json {
        ignoreUnknownKeys = true
        prettyPrint = true
    }

    @Test
    fun load_acceptsUtf8BomPrefixedJsonl() {
        val tempFile = File.createTempFile("benchmark-pack", ".jsonl")
        try {
            tempFile.writeText(
                "\uFEFF" + """{"benchmark_request_id":"case_1","run_name":"sft_v1_schema_forced","sample_id":"sample_1","case_category":"ambiguous","source_split":"test","runtime_mode":"pass1_only","input":{"task":"analyze_and_reply","user_profile":{"preferred_reply_length":"short","humor_preference":"light","tone_preference":"warm","dislikes":["too_long"],"conversation_goal":"keep_chat_natural"},"conversation_history":[{"speaker":"other","text":"Chao"}]}}""",
                Charsets.UTF_8,
            )
            val records = BenchmarkPackLoader(json).load(tempFile)
            assertEquals(1, records.size)
            assertEquals("case_1", records.first().benchmarkRequestId)
        } finally {
            tempFile.delete()
        }
    }

    @Test
    fun load_preservesUtf8VietnameseText() {
        val tempFile = File.createTempFile("benchmark-pack-vn", ".jsonl")
        try {
            tempFile.writeText(
                """{"benchmark_request_id":"case_vn","run_name":"sft_v1_schema_forced","sample_id":"sample_vn","case_category":"ambiguous","source_split":"test","runtime_mode":"pass1_only","input":{"task":"analyze_and_reply","user_profile":{"preferred_reply_length":"short","humor_preference":"light","tone_preference":"warm","dislikes":["too_dai"],"conversation_goal":"keep_chat_natural"},"conversation_history":[{"speaker":"other","text":"Haha nay bận quá."},{"speaker":"user","text":"Thấy bạn mất hút luôn ấy."},{"speaker":"other","text":"Ừa mấy nay hơi quay cuồng."}]}}""",
                Charsets.UTF_8,
            )

            val records = BenchmarkPackLoader(json).load(tempFile)
            val turns = records.first().input.conversationHistory
            assertEquals("Haha nay bận quá.", turns[0].text)
            assertEquals("Thấy bạn mất hút luôn ấy.", turns[1].text)
            assertEquals("Ừa mấy nay hơi quay cuồng.", turns[2].text)
        } finally {
            tempFile.delete()
        }
    }
}
