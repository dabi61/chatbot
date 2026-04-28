package com.datingassistant.benchmark

import com.datingassistant.benchmark.core.Analysis
import com.datingassistant.benchmark.core.BenchmarkRequestRecord
import com.datingassistant.benchmark.core.ConversationTurn
import com.datingassistant.benchmark.core.DefaultPromptFormatter
import com.datingassistant.benchmark.core.InferenceInput
import com.datingassistant.benchmark.core.Pass1Option
import com.datingassistant.benchmark.core.Pass1Output
import com.datingassistant.benchmark.core.UserProfile
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class PromptFormatterTest {
    private val json = Json {
        ignoreUnknownKeys = true
    }

    @Test
    fun formatPass1_canEmitCompactJsonForAndroidRuntime() {
        val formatter = DefaultPromptFormatter(json, compactPass1Input = true)
        val request = BenchmarkRequestRecord(
            benchmarkRequestId = "ambiguous__pass1_only",
            runName = "sft_v1_schema_forced",
            sampleId = "sample_0001",
            caseCategory = "ambiguous",
            sourceSplit = "train",
            runtimeMode = "pass1_only",
            input = InferenceInput(
                task = "analyze_and_reply",
                userProfile = UserProfile(
                    preferredReplyLength = "short",
                    humorPreference = "light",
                    tonePreference = "warm",
                    dislikes = listOf("too_long"),
                    conversationGoal = "keep_chat_natural",
                ),
                conversationHistory = listOf(
                    ConversationTurn("other", "Cuoi tuan nay ban ranh khong?"),
                ),
            ),
        )

        val prompt = formatter.formatPass1(request)
        val parsed = json.parseToJsonElement(prompt).jsonObject

        assertEquals("analyze_and_reply", parsed["task"]?.toString()?.trim('"'))
        assertNotNull(parsed["user_profile"])
        assertNotNull(parsed["conversation_history"])
        assertFalse(prompt.contains("\n"))
        assertFalse(prompt.contains("  "))
    }

    @Test
    fun androidFastPass1Prompt_keepsPlainReplyLinesShape() {
        val promptFile = listOf(
            File("../../configs/prompts/pass_1_android_fast_v1.txt"),
            File("../configs/prompts/pass_1_android_fast_v1.txt"),
        ).first { it.exists() }

        val prompt = promptFile.readText()

        assertTrue(prompt.contains("Return exactly 3 short reply lines"))
        assertTrue(prompt.contains("no JSON"))
        assertTrue(prompt.contains("Ke them di nha"))
        assertTrue(prompt.contains("Nghe cung on do"))
        assertTrue(prompt.contains("De bua nao tinh tiep"))
        assertFalse(prompt.contains("\"reply\""))
        assertFalse(prompt.contains("\"rationale\""))
        assertFalse(prompt.contains("\"analysis\":{"))
        assertFalse(prompt.contains("\"options\":["))
        assertTrue(prompt.contains("without accents"))
        assertTrue(prompt.contains("max 6 words"))
        assertFalse(prompt.contains("why reply", ignoreCase = true))
        assertFalse(prompt.contains("Fill only reply/rationale", ignoreCase = true))
        assertFalse(prompt.contains("fill only reply/rationale", ignoreCase = true))
        assertTrue(prompt.all { it.code in 0..127 })
    }

    @Test
    fun formatPass2_emitsSingleCompactJsonWithoutDuplicatedPass1Block() {
        val formatter = DefaultPromptFormatter(json)
        val request = BenchmarkRequestRecord(
            benchmarkRequestId = "reply_after_delay__pass1_and_pass2",
            runName = "sft_v1_schema_forced",
            sampleId = "sample_0012",
            caseCategory = "reply_after_delay",
            sourceSplit = "train",
            runtimeMode = "pass1_and_pass2",
            input = InferenceInput(
                task = "analyze_and_reply",
                userProfile = UserProfile(
                    preferredReplyLength = "short",
                    humorPreference = "light",
                    tonePreference = "practical",
                    dislikes = listOf("too_long", "too_formal"),
                    conversationGoal = "reply_after_delay",
                ),
                conversationHistory = listOf(
                    ConversationTurn("user", "Mấy nay mình hơi tối mắt luôn."),
                    ConversationTurn("other", "Bữa giờ mất hút ha."),
                ),
            ),
        )
        val pass1Output = Pass1Output(
            analysis = Analysis(
                intent = "reply_after_delay",
                moodUser = "slightly_anxious",
                moodOther = "light_and_receptive",
                userStyle = "friendly",
                otherStyle = "casual_and_easygoing",
                signalSummary = "Đối phương đang trêu nhẹ về việc rep chậm.",
                confidence = 0.81,
            ),
            options = listOf(
                Pass1Option("A", "ra"),
                Pass1Option("B", "rb"),
                Pass1Option("C", "rc"),
            ),
        )

        val prompt = formatter.formatPass2(request, pass1Output)
        val parsed = json.parseToJsonElement(prompt) as JsonObject

        assertEquals("score_and_select_best", parsed["task"]?.toString()?.trim('"'))
        assertNotNull(parsed["input"])
        assertNotNull(parsed["analysis"])
        assertNotNull(parsed["options"])
        assertEquals(3, parsed.getValue("options").jsonArray.size)
        assertFalse(prompt.contains("\n{"))
        assertFalse(prompt.contains("\"pass_1_output\""))
    }

    @Test
    fun formatPass2_canEmitCompactAndroidInput() {
        val formatter = DefaultPromptFormatter(json, compactPass2Input = true)
        val request = BenchmarkRequestRecord(
            benchmarkRequestId = "reply_after_delay__pass1_and_pass2",
            runName = "sft_v1_schema_forced",
            sampleId = "sample_0012",
            caseCategory = "reply_after_delay",
            sourceSplit = "train",
            runtimeMode = "pass1_and_pass2",
            input = InferenceInput(
                task = "analyze_and_reply",
                userProfile = UserProfile(
                    preferredReplyLength = "short",
                    humorPreference = "light",
                    tonePreference = "practical",
                    dislikes = listOf("too_long", "too_formal"),
                    conversationGoal = "reply_after_delay",
                ),
                conversationHistory = listOf(
                    ConversationTurn("user", "May nay minh hoi toi mat luon."),
                    ConversationTurn("other", "Bua gio mat hut ha."),
                ),
            ),
        )
        val pass1Output = Pass1Output(
            analysis = Analysis(
                intent = "reply_after_delay",
                moodUser = "neutral",
                moodOther = "light_and_receptive",
                userStyle = "friendly",
                otherStyle = "casual_and_easygoing",
                signalSummary = "unclear_signal_keep_light",
                confidence = 0.5,
            ),
            options = listOf(
                Pass1Option("A", "ra"),
                Pass1Option("B", "rb"),
                Pass1Option("C", "rc"),
            ),
        )

        val prompt = formatter.formatPass2(request, pass1Output)
        val parsed = json.parseToJsonElement(prompt).jsonObject
        val analysis = parsed.getValue("analysis").jsonObject

        assertNull(parsed["task"])
        assertNull(parsed["input"])
        assertNotNull(parsed["analysis"])
        assertNotNull(parsed["options"])
        assertEquals("reply_after_delay", analysis["intent"]?.toString()?.trim('"'))
        assertEquals("unclear_signal_keep_light", analysis["signal_summary"]?.toString()?.trim('"'))
        assertNull(analysis["mood_user"])
        assertEquals(3, parsed.getValue("options").jsonArray.size)
        assertFalse(prompt.contains("conversation_history"))
        assertFalse(prompt.contains("\"user_profile\""))
        assertFalse(prompt.contains("\n"))
    }

    @Test
    fun androidFastPass2Prompt_isCompactAsciiOnly() {
        val promptFile = listOf(
            File("../../configs/prompts/pass_2_android_fast_v1.txt"),
            File("../configs/prompts/pass_2_android_fast_v1.txt"),
        ).first { it.exists() }

        val prompt = promptFile.readText()

        assertTrue(prompt.contains("\"scores\""))
        assertTrue(prompt.contains("\"best_option_index\""))
        assertTrue(prompt.length < 700)
        assertTrue(prompt.all { it.code in 0..127 })
        assertFalse(prompt.contains("Ã"))
    }
}
