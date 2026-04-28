package com.datingassistant.benchmark.core

import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.encodeToJsonElement
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put

class MockModelLoader : ModelLoader {
    override val runnerType: String = "mock"
    override val promotedRunName: String? = null

    override suspend fun load(): Long = 3L
}

class DefaultPromptFormatter(
    private val json: Json,
    private val pass1SystemPromptText: String = "",
    private val pass2SystemPromptText: String = "",
    private val compactPass1Input: Boolean = false,
    private val compactPass2Input: Boolean = false,
) : PromptFormatter {
    private val promptJson = Json {
        ignoreUnknownKeys = true
        prettyPrint = true
        encodeDefaults = true
    }
    private val compactPromptJson = Json {
        ignoreUnknownKeys = true
        encodeDefaults = true
    }

    override fun pass1SystemPrompt(): String = pass1SystemPromptText

    override fun formatPass1(request: BenchmarkRequestRecord): String {
        if (compactPass1Input) {
            return compactPromptJson.encodeToString(request.input)
        }
        return promptJson.encodeToString(request.input)
    }

    override fun pass2SystemPrompt(): String = pass2SystemPromptText

    override fun formatPass2(request: BenchmarkRequestRecord, pass1Output: Pass1Output): String {
        if (compactPass2Input) {
            val payload = buildJsonObject {
                put(
                    "analysis",
                    buildJsonObject {
                        put("intent", pass1Output.analysis.intent)
                        put("signal_summary", pass1Output.analysis.signalSummary)
                    },
                )
                put("options", compactPromptJson.encodeToJsonElement(pass1Output.options))
            }
            return payload.toString()
        }
        val payload = buildJsonObject {
            put("task", "score_and_select_best")
            put("input", compactPromptJson.encodeToJsonElement(request.input))
            put("analysis", compactPromptJson.encodeToJsonElement(pass1Output.analysis))
            put("options", compactPromptJson.encodeToJsonElement(pass1Output.options))
        }
        return payload.toString()
    }
}

class MockPass1Runner(
    private val json: Json,
) : Pass1Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord): RawStageOutput {
        val scenario = MockScenarioCatalog.scenarioFor(request.caseCategory)
        val payload = Pass1Output(
            analysis = scenario.analysis,
            options = scenario.options.map { Pass1Option(reply = it.reply, rationale = it.rationale) },
        )
        return RawStageOutput(
            rawText = json.encodeToString(payload),
            firstTokenLatencyMs = 4L,
        )
    }
}

class MockPass2Runner(
    private val json: Json,
) : Pass2Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord, pass1Output: Pass1Output): RawStageOutput {
        val scenario = MockScenarioCatalog.scenarioFor(request.caseCategory)
        val payload = Pass2Output(
            options = scenario.options.map { option ->
                RankedOption(
                    reply = option.reply,
                    rationale = option.rationale,
                    scores = option.scores,
                    totalScore = computeTotalScore(option.scores),
                )
            },
            bestOptionIndex = scenario.bestOptionIndex,
        )
        return RawStageOutput(
            rawText = json.encodeToString(payload),
            firstTokenLatencyMs = 6L,
        )
    }
}

data class MockScenarioOption(
    val reply: String,
    val rationale: String,
    val scores: ScoreBundle,
)

data class MockScenario(
    val analysis: Analysis,
    val options: List<MockScenarioOption>,
    val bestOptionIndex: Int,
)

object MockScenarioCatalog {
    fun scenarioFor(caseCategory: String): MockScenario {
        return when (caseCategory) {
            "ambiguous" -> MockScenario(
                analysis = Analysis(
                    intent = "clarify_signal",
                    moodUser = "curious",
                    moodOther = "ambiguous",
                    userStyle = "careful",
                    otherStyle = "warm_but_brief",
                    signalSummary = "Tín hiệu vẫn còn lưng chừng. Nên giữ cửa mở nhưng không đẩy nhịp quá mạnh.",
                    confidence = 0.58,
                ),
                options = listOf(
                    MockScenarioOption(
                        reply = "Oke, khi nào bạn chốt được thì nhắn mình nhé.",
                        rationale = "Giữ nhịp nhẹ và không tự dồn kỳ vọng.",
                        scores = ScoreBundle(9, 9, 8, 8),
                    ),
                    MockScenarioOption(
                        reply = "Nghe vẫn hơi 50/50 đó nha haha.",
                        rationale = "Có đùa nhưng dễ tạo áp lực hơn mức cần.",
                        scores = ScoreBundle(7, 6, 8, 7),
                    ),
                    MockScenarioOption(
                        reply = "Ừ, cứ để tự nhiên thôi.",
                        rationale = "An toàn nhưng ít chủ động hơn phương án tốt nhất.",
                        scores = ScoreBundle(8, 8, 8, 8),
                    ),
                ),
                bestOptionIndex = 0,
            )

            "reply_after_delay" -> MockScenario(
                analysis = Analysis(
                    intent = "reply_after_delay",
                    moodUser = "slightly_anxious",
                    moodOther = "light_and_receptive",
                    userStyle = "friendly",
                    otherStyle = "casual_and_easygoing",
                    signalSummary = "Đối phương đang trêu nhẹ về việc rep chậm. Có thể đáp lại thoải mái và nhận nhẹ chuyện mất hút.",
                    confidence = 0.81,
                ),
                options = listOf(
                    MockScenarioOption(
                        reply = "Ừ mình vừa ngoi lên được đây, mấy nay bị deadline dí quá.",
                        rationale = "Tự nhiên, nhận nhẹ việc rep chậm và mở lại nhịp.",
                        scores = ScoreBundle(9, 9, 9, 8),
                    ),
                    MockScenarioOption(
                        reply = "Công nhận, mình lặn hơi lâu thật haha.",
                        rationale = "Nhẹ nhưng ít thêm ngữ cảnh hơn.",
                        scores = ScoreBundle(8, 8, 7, 8),
                    ),
                    MockScenarioOption(
                        reply = "Xin lỗi nha, mình không cố tình đâu.",
                        rationale = "Lịch sự nhưng nặng hơn mức cần.",
                        scores = ScoreBundle(7, 7, 7, 7),
                    ),
                ),
                bestOptionIndex = 0,
            )

            "dry_low_effort" -> MockScenario(
                analysis = Analysis(
                    intent = "recover_after_dry_reply",
                    moodUser = "guarded",
                    moodOther = "low_effort",
                    userStyle = "friendly",
                    otherStyle = "short_replies",
                    signalSummary = "Đối phương trả lời ngắn và ít mở thêm chủ đề. Nên đáp lại gọn, giữ nhịp nhưng tránh overinvest.",
                    confidence = 0.74,
                ),
                options = listOf(
                    MockScenarioOption(
                        reply = "Haha oke, vậy để mình kể bạn nghe chuyện vui hơn nè.",
                        rationale = "Cố kéo nhịp lên nhưng vẫn giữ giọng nhẹ.",
                        scores = ScoreBundle(8, 8, 8, 8),
                    ),
                    MockScenarioOption(
                        reply = "Oke nha.",
                        rationale = "An toàn nhưng quá ngắn và không giúp cuộc chat đi tiếp.",
                        scores = ScoreBundle(6, 7, 7, 7),
                    ),
                    MockScenarioOption(
                        reply = "Thấy bạn rep gọn ghê, chắc đang bận hả?",
                        rationale = "Có thể hợp lý nhưng hơi dễ tạo áp lực.",
                        scores = ScoreBundle(7, 6, 7, 6),
                    ),
                ),
                bestOptionIndex = 0,
            )

            "light_flirt" -> MockScenario(
                analysis = Analysis(
                    intent = "light_flirt",
                    moodUser = "playful",
                    moodOther = "playful",
                    userStyle = "flirty_light",
                    otherStyle = "playful",
                    signalSummary = "Nhịp nói chuyện đang mở và có thể flirt nhẹ. Nên vui, gọn và không làm quá tay.",
                    confidence = 0.79,
                ),
                options = listOf(
                    MockScenarioOption(
                        reply = "Vậy là mình được cộng điểm dễ thương rồi ha?",
                        rationale = "Playful, ngắn và đúng mức flirt nhẹ.",
                        scores = ScoreBundle(9, 9, 9, 9),
                    ),
                    MockScenarioOption(
                        reply = "Nghe câu này là mình dễ ảo tưởng lắm đó.",
                        rationale = "Có duyên nhưng hơi đẩy cảm xúc mạnh hơn.",
                        scores = ScoreBundle(8, 7, 8, 8),
                    ),
                    MockScenarioOption(
                        reply = "Thế mình lưu lại để dùng tiếp nha.",
                        rationale = "Nhẹ nhàng nhưng ít màu cá nhân hơn câu tốt nhất.",
                        scores = ScoreBundle(8, 8, 8, 8),
                    ),
                ),
                bestOptionIndex = 0,
            )

            "overthinking" -> MockScenario(
                analysis = Analysis(
                    intent = "keep_conversation_alive",
                    moodUser = "overthinking",
                    moodOther = "light_and_receptive",
                    userStyle = "self_conscious_but_friendly",
                    otherStyle = "casual_and_easygoing",
                    signalSummary = "Đối phương đang trấn an khá nhẹ. Câu phù hợp nên giúp user bớt căng mà vẫn giữ nhịp tự nhiên.",
                    confidence = 0.84,
                ),
                options = listOf(
                    MockScenarioOption(
                        reply = "Vậy mình đỡ ngại rồi, chứ nãy giờ tự dọa mình luôn.",
                        rationale = "Tự nhiên và đúng nhịp trấn an hiện tại.",
                        scores = ScoreBundle(9, 9, 8, 9),
                    ),
                    MockScenarioOption(
                        reply = "Nghe vậy là mình thở được rồi haha.",
                        rationale = "Ngắn, ấm và ít nặng nề.",
                        scores = ScoreBundle(8, 8, 9, 8),
                    ),
                    MockScenarioOption(
                        reply = "May ghê, chứ mình chuẩn bị viết lại cả đoạn luôn.",
                        rationale = "Ổn nhưng hơi làm nặng thêm phần overthinking.",
                        scores = ScoreBundle(8, 8, 8, 8),
                    ),
                ),
                bestOptionIndex = 0,
            )

            else -> scenarioFor("ambiguous")
        }
    }
}
