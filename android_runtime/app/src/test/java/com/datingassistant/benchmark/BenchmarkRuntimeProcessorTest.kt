package com.datingassistant.benchmark

import com.datingassistant.benchmark.core.Analysis
import com.datingassistant.benchmark.core.DefaultJsonParser
import com.datingassistant.benchmark.core.DefaultOutputMerger
import com.datingassistant.benchmark.core.DefaultSchemaValidator
import com.datingassistant.benchmark.core.FinalOutput
import com.datingassistant.benchmark.core.Pass1Option
import com.datingassistant.benchmark.core.Pass1Output
import com.datingassistant.benchmark.core.Pass2Output
import com.datingassistant.benchmark.core.RankedOption
import com.datingassistant.benchmark.core.ScoreBundle
import com.datingassistant.benchmark.core.computeTotalScore
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class BenchmarkRuntimeProcessorTest {
    private val json = Json {
        ignoreUnknownKeys = true
        prettyPrint = true
    }

    @Test
    fun parsePass1_allows_softRepair_whenJsonHasPrefixNoise() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val payload = Pass1Output(
            analysis = Analysis(
                intent = "reply_after_delay",
                moodUser = "slightly_anxious",
                moodOther = "light_and_receptive",
                userStyle = "friendly",
                otherStyle = "casual_and_easygoing",
                signalSummary = "Đối phương đang trêu nhẹ về việc rep chậm.",
                confidence = 0.8,
            ),
            options = listOf(
                Pass1Option("A", "ra"),
                Pass1Option("B", "rb"),
                Pass1Option("C", "rc"),
            ),
        )

        val parsed = parser.parsePass1("preface\n" + json.encodeToString(payload))
        assertEquals("soft_repair", parsed.stageUsed)
        assertNotNull(parsed.payload)
    }

    @Test
    fun outputMerger_recomputesTotalScore_fromScores() {
        val merger = DefaultOutputMerger()
        val pass1 = Pass1Output(
            analysis = Analysis(
                intent = "light_flirt",
                moodUser = "playful",
                moodOther = "playful",
                userStyle = "flirty_light",
                otherStyle = "playful",
                signalSummary = "Nhịp đang mở.",
                confidence = 0.75,
            ),
            options = listOf(
                Pass1Option("A", "ra"),
                Pass1Option("B", "rb"),
                Pass1Option("C", "rc"),
            ),
        )
        val scores = ScoreBundle(9, 8, 8, 9)
        val pass2 = Pass2Output(
            options = listOf(
                RankedOption("A", "ra", scores, 0.0),
                RankedOption("B", "rb", scores, 0.0),
                RankedOption("C", "rc", scores, 0.0),
            ),
            bestOptionIndex = 1,
        )

        val merged = merger.merge(pass1, pass2)
        assertEquals(computeTotalScore(scores), merged.options[0].totalScore, 0.001)
    }

    @Test
    fun parsePass1_acceptsFinalContract_whenUnknownKeysAreIgnored() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val scores = ScoreBundle(9, 8, 8, 9)
        val payload = FinalOutput(
            analysis = Analysis(
                intent = "light_flirt",
                moodUser = "playful",
                moodOther = "playful",
                userStyle = "flirty_light",
                otherStyle = "playful",
                signalSummary = "Nhịp đang mở.",
                confidence = 0.75,
            ),
            options = listOf(
                RankedOption("A", "ra", scores, computeTotalScore(scores)),
                RankedOption("B", "rb", scores, computeTotalScore(scores)),
                RankedOption("C", "rc", scores, computeTotalScore(scores)),
            ),
            bestOptionIndex = 1,
        )

        val parsed = parser.parsePass1(json.encodeToString(payload))
        assertEquals("strict", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("A", parsed.payload!!.options.first().reply)
    }

    @Test
    fun parsePass1_projectsNearMiss_whenTopLevelPass1OutputNeedsDefaults() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "user_tone": "warm",
                "other_tone": "warm"
              },
              "pass_1_output": [
                {
                  "reply": "A",
                  "rationale": "ra"
                },
                {
                  "reply": "B",
                  "rationale": "rb"
                },
                {
                  "reply": "C",
                  "rationale": "rc"
                }
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("near_miss_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("keep_conversation_alive", parsed.payload!!.analysis.intent)
        assertEquals("neutral", parsed.payload!!.analysis.moodUser)
        assertEquals("warm", parsed.payload!!.analysis.moodOther)
        assertEquals("Tín hiệu còn chưa rõ, nên giữ nhịp nhẹ và tự nhiên.", parsed.payload!!.analysis.signalSummary)
        assertEquals(0.5, parsed.payload!!.analysis.confidence, 0.0)
    }

    @Test
    fun parsePass1_projectsNearMiss_whenReformattedAnalysisNeedsEnumNormalization() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "intent": "maintain_playful_tone",
                "mood_user": "neutral",
                "mood_other": "warm_and_receptive",
                "user_style": "friendly",
                "other_style": "casual_and_easygoing"
              },
              "options": [
                {
                  "reply": "A",
                  "rationale": "ra"
                },
                {
                  "reply": "B",
                  "rationale": "rb"
                },
                {
                  "reply": "C",
                  "rationale": "rc"
                }
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("near_miss_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("light_and_receptive", parsed.payload!!.analysis.moodOther)
        assertEquals("Tín hiệu còn chưa rõ, nên giữ nhịp nhẹ và tự nhiên.", parsed.payload!!.analysis.signalSummary)
        assertEquals(0.5, parsed.payload!!.analysis.confidence, 0.0)
    }

    @Test
    fun parsePass1_projectsNearMiss_whenPass1OutputWrapsAnalysisAndReplyOptions() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "task": "analyze_and_reply",
              "pass_1_output": [
                {
                  "analysis": "Signal is still mixed, keep it light.",
                  "reply_options": [
                    {
                      "reply": "A",
                      "rationale": "ra"
                    },
                    {
                      "reply": "B",
                      "rationale": "rb"
                    },
                    {
                      "reply": "C",
                      "rationale": "rc"
                    }
                  ]
                }
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("near_miss_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("Signal is still mixed, keep it light.", parsed.payload!!.analysis.signalSummary)
        assertEquals("A", parsed.payload!!.options.first().reply)
    }

    @Test
    fun parsePass1_rejectsNearMiss_whenCanonicalEnumIsStillInvalid() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "intent": "keep_conversation_alive",
                "mood_user": "neutral",
                "mood_other": "very_excited",
                "user_style": "friendly",
                "other_style": "casual_and_easygoing",
                "signal_summary": "Still unclear.",
                "confidence": 0.4
              },
              "options": [
                {
                  "reply": "A",
                  "rationale": "ra"
                },
                {
                  "reply": "B",
                  "rationale": "rb"
                },
                {
                  "reply": "C",
                  "rationale": "rc"
                }
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("analysis.mood_other is invalid") })
    }

    @Test
    fun parsePass1_rejectsNearMiss_whenOptionsAreIncomplete() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "other_tone": "warm"
              },
              "pass_1_output": [
                {
                  "reply": "A",
                  "rationale": "ra"
                },
                {
                  "reply": "",
                  "rationale": "rb"
                }
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("pass1 must return exactly 3 options") })
    }

    @Test
    fun parsePass1_projectsNearMiss_whenFastOutputUsesObservedChatAliases() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "intent": "keep_chat_natural",
                "mood_user": "warm",
                "mood_other": "friendly",
                "user_style": "friendly",
                "other_style": "friendly",
                "signal_summary": "friendly_reply",
                "confidence": 0.9
              },
              "options": [
                {"reply": "A", "rationale": "ra"},
                {"reply": "B", "rationale": "rb"},
                {"reply": "C", "rationale": "rc"}
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("near_miss_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("keep_conversation_alive", parsed.payload!!.analysis.intent)
        assertEquals("neutral", parsed.payload!!.analysis.moodUser)
        assertEquals("warm", parsed.payload!!.analysis.moodOther)
        assertEquals("casual_and_easygoing", parsed.payload!!.analysis.otherStyle)
    }

    @Test
    fun parsePass1_projectsNearMiss_whenFastOutputUsesReplyAfterDelayAliases() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "intent": "reply_after_delay",
                "mood_user": "happy",
                "mood_other": "friendly",
                "user_style": "casual",
                "other_style": "friendly",
                "signal_summary": "friendly_reply",
                "confidence": 0.9
              },
              "options": [
                {"reply": "A", "rationale": "ra"},
                {"reply": "B", "rationale": "rb"},
                {"reply": "C", "rationale": "rc"}
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("near_miss_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("reply_after_delay", parsed.payload!!.analysis.intent)
        assertEquals("neutral", parsed.payload!!.analysis.moodUser)
        assertEquals("warm", parsed.payload!!.analysis.moodOther)
        assertEquals("friendly", parsed.payload!!.analysis.userStyle)
    }

    @Test
    fun parsePass1_projectsNearMiss_whenFastOutputUsesInformLocationAndBlankRationale() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "intent": "inform_location",
                "mood_user": "neutral",
                "mood_other": "friendly",
                "user_style": "informative",
                "other_style": "informative",
                "signal_summary": "neutral",
                "confidence": 0.9
              },
              "options": [
                {"reply": "A", "rationale": ""},
                {"reply": "B", "rationale": ""},
                {"reply": "C", "rationale": ""}
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("near_miss_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("keep_conversation_alive", parsed.payload!!.analysis.intent)
        assertEquals("friendly", parsed.payload!!.analysis.userStyle)
        assertEquals("casual_and_easygoing", parsed.payload!!.analysis.otherStyle)
        assertEquals(
            "Giữ phản hồi ngắn, nhẹ và phù hợp ngữ cảnh.",
            parsed.payload!!.options.first().rationale,
        )
    }

    @Test
    fun parsePass1_rejectsNearMiss_whenObservedShapeHasUnknownEnumAlias() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "intent": "invented_intent",
                "mood_user": "neutral",
                "mood_other": "friendly",
                "user_style": "friendly",
                "other_style": "friendly",
                "signal_summary": "friendly_reply",
                "confidence": 0.9
              },
              "options": [
                {"reply": "A", "rationale": "ra"},
                {"reply": "B", "rationale": "rb"},
                {"reply": "C", "rationale": "rc"}
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("analysis.intent is invalid") })
    }

    @Test
    fun parsePass1_rejectsNearMiss_whenObservedShapeIsMissingReply() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {
              "analysis": {
                "intent": "keep_chat_natural",
                "mood_user": "warm",
                "mood_other": "friendly",
                "user_style": "friendly",
                "other_style": "friendly",
                "signal_summary": "friendly_reply",
                "confidence": 0.9
              },
              "options": [
                {"rationale": "ra"},
                {"reply": "B", "rationale": "rb"},
                {"reply": "C", "rationale": "rc"}
              ]
            }
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("near_miss pass1 shape was not recognized") })
    }

    @Test
    fun parsePass1_projectsDetachedOptions_whenModelSplitsAnalysisAndArray() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"analysis":{"intent":"keep_conversation_alive","mood_user":"neutral","mood_other":"ambiguous","user_style":"friendly","other_style":"casual_and_easygoing","signal_summary":"unclear_signal_keep_light","confidence":0.5}}
            [
              {"reply":"A","rationale":"ra"},
              {"reply":"B","rationale":"rb"},
              {"reply":"C","rationale":"rc"}
            ]
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("detached_options_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("unclear_signal_keep_light", parsed.payload!!.analysis.signalSummary)
        assertEquals("A", parsed.payload!!.options.first().reply)
    }

    @Test
    fun parsePass1_projectsDetachedOptions_withAliasesAndBlankRationale() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"analysis":{"intent":"keep_chat_natural","mood_user":"warm","mood_other":"friendly","user_style":"informative","other_style":"informative","signal_summary":"friendly_reply","confidence":0.9}}
            [
              {"reply":"A","rationale":""},
              {"reply":"B","rationale":""},
              {"reply":"C","rationale":""}
            ]
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("detached_options_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("keep_conversation_alive", parsed.payload!!.analysis.intent)
        assertEquals("neutral", parsed.payload!!.analysis.moodUser)
        assertEquals("warm", parsed.payload!!.analysis.moodOther)
        assertEquals("friendly", parsed.payload!!.analysis.userStyle)
        assertTrue(parsed.payload!!.options.all { it.rationale.isNotBlank() })
    }

    @Test
    fun parsePass1_rejectsDetachedOptions_whenArrayHasTooFewOptions() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"analysis":{"intent":"keep_conversation_alive","mood_user":"neutral","mood_other":"ambiguous","user_style":"friendly","other_style":"casual_and_easygoing","signal_summary":"unclear_signal_keep_light","confidence":0.5}}
            [
              {"reply":"A","rationale":"ra"},
              {"reply":"B","rationale":"rb"}
            ]
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("pass1 must return exactly 3 options") })
    }

    @Test
    fun parsePass1_rejectsDetachedOptions_whenArrayIsTruncated() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"analysis":{"intent":"keep_conversation_alive","mood_user":"neutral","mood_other":"ambiguous","user_style":"friendly","other_style":"casual_and_easygoing","signal_summary":"unclear_signal_keep_light","confidence":0.5}}
            [
              {"reply":"A","rationale":"ra"},
              {"reply":"B","rationale":"rb"},
              {"reply":"C","rationale":"rc"}
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("detached_options array parse failed") })
    }

    @Test
    fun parsePass1_rejectsDetachedOptions_whenRootHasNoAnalysis() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"task":"pass1"}
            [
              {"reply":"A","rationale":"ra"},
              {"reply":"B","rationale":"rb"},
              {"reply":"C","rationale":"rc"}
            ]
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("detached_options root object must contain analysis") })
    }

    @Test
    fun parsePass1_projectsStandaloneOptions_whenModelReturnsThreeReplyObjects() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"reply":"A","rationale":"fits tone"}
            {"reply":"B","rationale":"fits tone"}
            {"reply":"C","rationale":"fits tone"}
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("standalone_options_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("keep_conversation_alive", parsed.payload!!.analysis.intent)
        assertEquals("A", parsed.payload!!.options.first().reply)
    }

    @Test
    fun parsePass1_projectsStandaloneOptions_withBlankRationale() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"reply":"A","rationale":""}
            {"reply":"B","rationale":""}
            {"reply":"C","rationale":""}
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("standalone_options_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertTrue(parsed.payload!!.options.all { it.rationale.isNotBlank() })
    }

    @Test
    fun parsePass1_rejectsStandaloneOptions_whenOnlyOneReplyObject() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """{"reply":"A","rationale":"fits tone"}"""

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("standalone_options must contain exactly 3 option objects") })
    }

    @Test
    fun parsePass1_rejectsStandaloneOptions_whenReplyIsBlank() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"reply":"A","rationale":"fits tone"}
            {"reply":"","rationale":"fits tone"}
            {"reply":"C","rationale":"fits tone"}
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("options[1].reply is blank") })
    }

    @Test
    fun parsePass1_projectsPlainReplyLines_whenModelDropsJson() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            Ke them di nha
            Nghe cung on do
            De bua nao tinh tiep
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("plain_lines_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("Ke them di nha", parsed.payload!!.options.first().reply)
        assertTrue(parsed.payload!!.options.all { it.rationale.isNotBlank() })
    }

    @Test
    fun parsePass1_rejectsPlainReplyLines_whenLineCountIsWrong() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            Ke them di nha
            Nghe cung on do
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("plain_lines must contain exactly 3 non-empty reply lines") })
    }

    @Test
    fun parsePass1_rejectsPlainReplyLines_whenLineLooksLikeJson() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val rawText = """
            {"reply":"A"}
            Nghe cung on do
            De bua nao tinh tiep
        """.trimIndent()

        val parsed = parser.parsePass1(rawText)
        assertEquals("strict_failed", parsed.stageUsed)
        assertNull(parsed.payload)
        assertTrue(parsed.errors.any { it.contains("plain_lines contains unsupported markup") })
    }

    @Test
    fun parsePass2_projectsCompactScores_whenPass1OptionsAreProvided() {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        val pass1 = Pass1Output(
            analysis = Analysis(
                intent = "reply_after_delay",
                moodUser = "slightly_anxious",
                moodOther = "light_and_receptive",
                userStyle = "friendly",
                otherStyle = "casual_and_easygoing",
                signalSummary = "Đối phương đang trêu nhẹ về việc rep chậm.",
                confidence = 0.8,
            ),
            options = listOf(
                Pass1Option("A", "ra"),
                Pass1Option("B", "rb"),
                Pass1Option("C", "rc"),
            ),
        )
        val rawText = """
            {
              "scores": [
                {
                  "relevance": 9,
                  "personal_fit": 8,
                  "naturalness": 8,
                  "tone_fit": 8
                },
                {
                  "relevance": 8,
                  "personal_fit": 7,
                  "naturalness": 7,
                  "tone_fit": 8
                },
                {
                  "relevance": 7,
                  "personal_fit": 7,
                  "naturalness": 7,
                  "tone_fit": 7
                }
              ],
              "best_option_index": 0
            }
        """.trimIndent()

        val parsed = parser.parsePass2(rawText, pass1)
        assertEquals("compact_projection", parsed.stageUsed)
        assertNotNull(parsed.payload)
        assertEquals("A", parsed.payload!!.options.first().reply)
        assertEquals(8.35, parsed.payload!!.options.first().totalScore, 0.001)
        assertEquals(0, parsed.payload!!.bestOptionIndex)
    }
}
