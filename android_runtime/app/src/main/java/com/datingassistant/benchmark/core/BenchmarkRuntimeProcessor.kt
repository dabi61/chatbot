package com.datingassistant.benchmark.core

import kotlinx.serialization.SerializationException
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

private val ALLOWED_INTENTS = setOf(
    "keep_conversation_alive",
    "reply_after_delay",
    "test_interest",
    "recover_after_dry_reply",
    "clarify_signal",
    "light_flirt",
    "respond_to_flirt",
    "reengage_after_coldness",
    "avoid_overinvesting",
    "maintain_playful_tone",
)

private val ALLOWED_MOOD_USERS = setOf(
    "excited",
    "hopeful",
    "curious",
    "neutral",
    "slightly_anxious",
    "confused",
    "overthinking",
    "guarded",
    "playful",
    "disappointed",
)

private val ALLOWED_MOOD_OTHERS = setOf(
    "warm",
    "light_and_receptive",
    "playful",
    "polite_but_distant",
    "ambiguous",
    "dry",
    "low_effort",
    "engaged",
    "inconsistent",
    "neutral",
)

private val ALLOWED_USER_STYLES = setOf(
    "direct",
    "friendly",
    "playful",
    "self_conscious_but_friendly",
    "shy",
    "low_texting_effort",
    "expressive",
    "careful",
    "dry_humor",
    "flirty_light",
)

private val ALLOWED_OTHER_STYLES = setOf(
    "casual_and_easygoing",
    "short_replies",
    "playful",
    "engaged",
    "formal",
    "low_effort",
    "attentive",
    "inconsistent",
    "reserved",
    "warm_but_brief",
)

private const val DEFAULT_INTENT = "keep_conversation_alive"
private const val DEFAULT_MOOD_USER = "neutral"
private const val DEFAULT_MOOD_OTHER = "ambiguous"
private const val DEFAULT_USER_STYLE = "friendly"
private const val DEFAULT_OTHER_STYLE = "casual_and_easygoing"
private const val DEFAULT_SIGNAL_SUMMARY = "Tín hiệu còn chưa rõ, nên giữ nhịp nhẹ và tự nhiên."
private const val DEFAULT_CONFIDENCE = 0.5
private const val DEFAULT_OPTION_RATIONALE = "Giữ phản hồi ngắn, nhẹ và phù hợp ngữ cảnh."

private val INTENT_ALIASES = mapOf(
    "keep_chat_natural" to "keep_conversation_alive",
    "inform_location" to "keep_conversation_alive",
)

private val MOOD_USER_ALIASES = mapOf(
    "warm" to "neutral",
    "friendly" to "neutral",
    "happy" to "neutral",
    "light" to "neutral",
)

private val MOOD_OTHER_ALIASES = mapOf(
    "warm_and_receptive" to "light_and_receptive",
    "friendly" to "warm",
)

private val USER_STYLE_ALIASES = mapOf(
    "casual" to "friendly",
    "informative" to "friendly",
    "formal" to "careful",
)

private val OTHER_STYLE_ALIASES = mapOf(
    "friendly" to "casual_and_easygoing",
    "informative" to "casual_and_easygoing",
)

class DefaultJsonParser(
    private val json: Json,
    private val validator: SchemaValidator,
) : JsonParser {
    @OptIn(ExperimentalSerializationApi::class)
    private val tolerantJson = Json(json) {
        allowTrailingComma = true
    }

    override fun parsePass1(rawText: String): ParseResult<Pass1Output> {
        val trimmed = rawText.trim()
        val strict = decodePass1(trimmed)
        if (strict.payload != null && validator.validatePass1(strict.payload).isEmpty()) {
            return strict.copy(stageUsed = "strict")
        }
        val repairedText = extractFirstJsonObject(rawText)
        if (repairedText != null) {
            val repaired = decodePass1(repairedText)
            if (repaired.payload != null && validator.validatePass1(repaired.payload).isEmpty()) {
                return repaired.copy(stageUsed = "soft_repair")
            }
        }
        val projected = projectPass1FromFinal(rawText)
        if (projected.payload != null) {
            return projected
        }
        val detached = projectPass1DetachedOptions(
            trimmed,
            "detached_options_projection",
            json,
            validator,
        )
        if (detached.payload != null) {
            return detached
        }
        val detachedSoft = trimmed.indexOf('{').takeIf { it > 0 }?.let { jsonStart ->
            projectPass1DetachedOptions(
                trimmed.substring(jsonStart),
                "detached_options_projection_soft_repair",
                json,
                validator,
            )
        }
        if (detachedSoft?.payload != null) {
            return detachedSoft
        }
        val standaloneOptions = projectPass1StandaloneOptions(
            trimmed,
            "standalone_options_projection",
            json,
            validator,
        )
        if (standaloneOptions.payload != null) {
            return standaloneOptions
        }
        val standaloneOptionsSoft = trimmed.indexOf('{').takeIf { it > 0 }?.let { jsonStart ->
            projectPass1StandaloneOptions(
                trimmed.substring(jsonStart),
                "standalone_options_projection_soft_repair",
                json,
                validator,
            )
        }
        if (standaloneOptionsSoft?.payload != null) {
            return standaloneOptionsSoft
        }
        val plainLines = projectPass1PlainReplyLines(
            trimmed,
            "plain_lines_projection",
            validator,
        )
        if (plainLines.payload != null) {
            return plainLines
        }
        val nearMiss = projectPass1NearMiss(trimmed, "near_miss_projection")
        if (nearMiss.payload != null) {
            return nearMiss
        }
        val repairedNearMiss = if (repairedText != null && repairedText != trimmed) {
            projectPass1NearMiss(repairedText, "near_miss_projection_soft_repair")
        } else {
            null
        }
        if (repairedNearMiss?.payload != null) {
            return repairedNearMiss
        }
        val repairErrors = if (repairedText != null) decodePass1(repairedText).errors else emptyList()
        return ParseResult(
            payload = null,
            stageUsed = "strict_failed",
            errors = strict.errors +
                repairErrors +
                projected.errors +
                detached.errors +
                (detachedSoft?.errors ?: emptyList()) +
                standaloneOptions.errors +
                (standaloneOptionsSoft?.errors ?: emptyList()) +
                plainLines.errors +
                nearMiss.errors +
                (repairedNearMiss?.errors ?: emptyList()),
        )
    }

    override fun parsePass2(rawText: String, pass1Output: Pass1Output?): ParseResult<Pass2Output> {
        val trimmed = rawText.trim()
        val strict = decodePass2(trimmed)
        if (strict.payload != null && validator.validatePass2(strict.payload).isEmpty()) {
            return strict.copy(stageUsed = "strict")
        }
        val repairedText = extractFirstJsonObject(rawText)
        if (repairedText != null) {
            val repaired = decodePass2(repairedText)
            if (repaired.payload != null && validator.validatePass2(repaired.payload).isEmpty()) {
                return repaired.copy(stageUsed = "soft_repair")
            }
        }
        val projected = projectPass2FromFinal(rawText)
        if (projected.payload != null) {
            return projected
        }
        val compact = if (pass1Output != null) {
            projectPass2Compact(trimmed, pass1Output, "compact_projection")
        } else {
            null
        }
        if (compact?.payload != null) {
            return compact
        }
        val repairedCompact = if (pass1Output != null && repairedText != null && repairedText != trimmed) {
            projectPass2Compact(repairedText, pass1Output, "compact_projection_soft_repair")
        } else {
            null
        }
        if (repairedCompact?.payload != null) {
            return repairedCompact
        }
        val repairErrors = if (repairedText != null) decodePass2(repairedText).errors else emptyList()
        return ParseResult(
            payload = null,
            stageUsed = "strict_failed",
            errors = strict.errors + repairErrors + projected.errors + (compact?.errors ?: emptyList()) + (repairedCompact?.errors ?: emptyList()),
        )
    }

    private fun decodePass1(rawText: String): ParseResult<Pass1Output> =
        try {
            ParseResult(
                payload = json.decodeFromString<Pass1Output>(rawText),
                stageUsed = "strict",
            )
        } catch (error: SerializationException) {
            ParseResult(
                payload = null,
                stageUsed = "strict_failed",
                errors = listOf(error.message ?: "Unknown pass1 parse error"),
            )
        }

    private fun decodePass2(rawText: String): ParseResult<Pass2Output> =
        try {
            ParseResult(
                payload = tolerantJson.decodeFromString<Pass2Output>(rawText),
                stageUsed = "strict",
            )
        } catch (error: SerializationException) {
            ParseResult(
                payload = null,
                stageUsed = "strict_failed",
                errors = listOf(error.message ?: "Unknown pass2 parse error"),
            )
        }

    private fun decodeFinal(rawText: String): ParseResult<FinalOutput> =
        try {
            ParseResult(
                payload = json.decodeFromString<FinalOutput>(rawText),
                stageUsed = "strict",
            )
        } catch (error: SerializationException) {
            ParseResult(
                payload = null,
                stageUsed = "strict_failed",
                errors = listOf(error.message ?: "Unknown final parse error"),
            )
        }

    private fun projectPass1FromFinal(rawText: String): ParseResult<Pass1Output> {
        val strict = decodeFinal(rawText.trim())
        if (strict.payload != null && validator.validateFinal(strict.payload).isEmpty()) {
            return ParseResult(
                payload = strict.payload.toPass1Output(),
                stageUsed = "final_contract_projection",
            )
        }

        val repairedText = extractFirstJsonObject(rawText)
        if (repairedText != null) {
            val repaired = decodeFinal(repairedText)
            if (repaired.payload != null && validator.validateFinal(repaired.payload).isEmpty()) {
                return ParseResult(
                    payload = repaired.payload.toPass1Output(),
                    stageUsed = "final_contract_projection_soft_repair",
                )
            }
            return ParseResult(
                payload = null,
                stageUsed = "final_contract_projection_failed",
                errors = strict.errors + repaired.errors,
            )
        }

        return ParseResult(
            payload = null,
            stageUsed = "final_contract_projection_failed",
            errors = strict.errors,
        )
    }

    private fun projectPass2Compact(
        rawText: String,
        pass1Output: Pass1Output,
        stageUsed: String,
    ): ParseResult<Pass2Output> {
        val compact = try {
            tolerantJson.decodeFromString<CompactPass2Output>(rawText)
        } catch (error: SerializationException) {
            return ParseResult(
                payload = null,
                stageUsed = "${stageUsed}_failed",
                errors = listOf(error.message ?: "Unknown compact pass2 parse error"),
            )
        }

        if (compact.scores.size != pass1Output.options.size) {
            return ParseResult(
                payload = null,
                stageUsed = "${stageUsed}_failed",
                errors = listOf("compact pass2 scores count does not match pass1 options"),
            )
        }

        val projected = Pass2Output(
            options = pass1Output.options.zip(compact.scores).map { (option, scores) ->
                RankedOption(
                    reply = option.reply,
                    rationale = option.rationale,
                    scores = scores,
                    totalScore = computeTotalScore(scores),
                )
            },
            bestOptionIndex = compact.bestOptionIndex,
        )
        val validationErrors = validator.validatePass2(projected)
        if (validationErrors.isEmpty()) {
            return ParseResult(
                payload = projected,
                stageUsed = stageUsed,
            )
        }
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = validationErrors,
        )
    }

    private fun projectPass1NearMiss(rawText: String, stageUsed: String): ParseResult<Pass1Output> {
        val jsonElement = try {
            json.parseToJsonElement(rawText)
        } catch (error: SerializationException) {
            return ParseResult(
                payload = null,
                stageUsed = "${stageUsed}_failed",
                errors = listOf(error.message ?: "Unknown near-miss pass1 parse error"),
            )
        } catch (error: IllegalArgumentException) {
            return ParseResult(
                payload = null,
                stageUsed = "${stageUsed}_failed",
                errors = listOf(error.message ?: "Unknown near-miss pass1 parse error"),
            )
        }

        val root = jsonElement as? JsonObject ?: return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("near_miss pass1 root must be a JSON object"),
        )

        val projected = root.toNearMissPass1Output() ?: return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("near_miss pass1 shape was not recognized"),
        )

        val validationErrors = validator.validatePass1(projected)
        if (validationErrors.isEmpty()) {
            return ParseResult(
                payload = projected,
                stageUsed = stageUsed,
            )
        }

        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = validationErrors,
        )
    }

    private fun projectPass2FromFinal(rawText: String): ParseResult<Pass2Output> {
        val strict = decodeFinal(rawText.trim())
        if (strict.payload != null && validator.validateFinal(strict.payload).isEmpty()) {
            return ParseResult(
                payload = strict.payload.toPass2Output(),
                stageUsed = "final_contract_projection",
            )
        }

        val repairedText = extractFirstJsonObject(rawText)
        if (repairedText != null) {
            val repaired = decodeFinal(repairedText)
            if (repaired.payload != null && validator.validateFinal(repaired.payload).isEmpty()) {
                return ParseResult(
                    payload = repaired.payload.toPass2Output(),
                    stageUsed = "final_contract_projection_soft_repair",
                )
            }
            return ParseResult(
                payload = null,
                stageUsed = "final_contract_projection_failed",
                errors = strict.errors + repaired.errors,
            )
        }

        return ParseResult(
            payload = null,
            stageUsed = "final_contract_projection_failed",
            errors = strict.errors,
        )
    }
}

@Serializable
private data class CompactPass2Output(
    val scores: List<ScoreBundle>,
    @SerialName("best_option_index") val bestOptionIndex: Int,
)

class DefaultSchemaValidator : SchemaValidator {
    override fun validatePass1(output: Pass1Output): List<String> {
        val errors = mutableListOf<String>()
        val analysis = output.analysis
        if (analysis.intent !in ALLOWED_INTENTS) errors += "analysis.intent is invalid"
        if (analysis.moodUser !in ALLOWED_MOOD_USERS) errors += "analysis.mood_user is invalid"
        if (analysis.moodOther !in ALLOWED_MOOD_OTHERS) errors += "analysis.mood_other is invalid"
        if (analysis.userStyle !in ALLOWED_USER_STYLES) errors += "analysis.user_style is invalid"
        if (analysis.otherStyle !in ALLOWED_OTHER_STYLES) errors += "analysis.other_style is invalid"
        if (analysis.signalSummary.isBlank()) errors += "analysis.signal_summary is blank"
        if (analysis.confidence !in 0.0..1.0) errors += "analysis.confidence is out of range"
        if (output.options.size != 3) errors += "pass1 must return exactly 3 options"
        output.options.forEachIndexed { index, option ->
            if (option.reply.isBlank()) errors += "options[$index].reply is blank"
            if (option.rationale.isBlank()) errors += "options[$index].rationale is blank"
        }
        return errors
    }

    override fun validatePass2(output: Pass2Output): List<String> {
        val errors = mutableListOf<String>()
        if (output.options.size != 3) errors += "pass2 must return exactly 3 options"
        output.options.forEachIndexed { index, option ->
            if (option.reply.isBlank()) errors += "options[$index].reply is blank"
            if (option.rationale.isBlank()) errors += "options[$index].rationale is blank"
            val scores = option.scores
            listOf(
                scores.relevance,
                scores.personalFit,
                scores.naturalness,
                scores.toneFit,
            ).forEach { value ->
                if (value !in 1..10) errors += "options[$index].scores contains a value outside 1..10"
            }
            val expected = computeTotalScore(scores)
            if (kotlin.math.abs(option.totalScore - expected) > 0.01) {
                errors += "options[$index].total_score does not match score formula"
            }
        }
        if (output.bestOptionIndex !in 0..2) errors += "best_option_index is invalid"
        return errors
    }

    override fun validateFinal(output: FinalOutput): List<String> {
        val pass1Errors = validatePass1(Pass1Output(output.analysis, output.options.map { Pass1Option(it.reply, it.rationale) }))
        val pass2Errors = validatePass2(Pass2Output(output.options, output.bestOptionIndex))
        return pass1Errors + pass2Errors
    }
}

class DefaultOutputMerger : OutputMerger {
    override fun merge(pass1Output: Pass1Output, pass2Output: Pass2Output): FinalOutput {
        return FinalOutput(
            analysis = pass1Output.analysis,
            options = pass2Output.options.map { option ->
                option.copy(totalScore = computeTotalScore(option.scores))
            },
            bestOptionIndex = pass2Output.bestOptionIndex,
        )
    }
}

class DefaultRetryHandler : RetryHandler {
    override suspend fun reformat(stageName: String, inputPrompt: String, rawText: String): String? = null
}

class DefaultFallbackHandler : FallbackHandler {
    override fun extractReplyFallback(rawText: String): ReplyOnlyFallback? {
        val marker = "\"reply\""
        val markerIndex = rawText.indexOf(marker)
        if (markerIndex == -1) return null
        val colonIndex = rawText.indexOf(':', markerIndex)
        if (colonIndex == -1) return null
        val firstQuoteIndex = rawText.indexOf('"', colonIndex + 1)
        if (firstQuoteIndex == -1) return null
        val secondQuoteIndex = rawText.indexOf('"', firstQuoteIndex + 1)
        if (secondQuoteIndex == -1) return null
        val reply = rawText.substring(firstQuoteIndex + 1, secondQuoteIndex).trim()
        if (reply.isBlank()) return null
        return ReplyOnlyFallback(reply = reply)
    }
}

class DefaultBenchmarkRecorder : BenchmarkRecorder {
    override fun buildAggregate(
        firstLoadTimeMs: Long,
        caseResults: List<BenchmarkCaseResult>,
        peakRamMb: Int,
        batteryStart: BatterySnapshot,
        batteryEnd: BatterySnapshot,
    ): BenchmarkAggregate {
        val count = caseResults.size.coerceAtLeast(1)
        val parsePassRate = caseResults.count { it.parsePass }.toDouble() / count
        val fallbackRate = caseResults.count { it.replyOnlyFallbackUsed }.toDouble() / count
        val controlledErrorRate = caseResults.count { it.controlledError }.toDouble() / count
        val avgFirstTokenLatency = caseResults.sumOf { it.firstTokenLatencyMs } / count.toDouble()
        val avgEndToEndLatency = caseResults.sumOf { it.endToEndLatencyMs } / count.toDouble()

        val batteryDelta = if (batteryStart.levelPercent != null && batteryEnd.levelPercent != null) {
            (batteryStart.levelPercent - batteryEnd.levelPercent).toDouble()
        } else {
            null
        }

        val temperatureDelta = if (batteryStart.temperatureC != null && batteryEnd.temperatureC != null) {
            batteryEnd.temperatureC - batteryStart.temperatureC
        } else {
            null
        }

        return BenchmarkAggregate(
            firstLoadTimeMs = firstLoadTimeMs,
            parsePassRate = parsePassRate,
            replyOnlyFallbackRate = fallbackRate,
            controlledErrorRate = controlledErrorRate,
            avgFirstTokenLatencyMs = avgFirstTokenLatency,
            avgEndToEndLatencyMs = avgEndToEndLatency,
            peakRamMb = peakRamMb,
            batteryDeltaPercent = batteryDelta,
            temperatureDeltaC = temperatureDelta,
        )
    }
}

private fun extractFirstJsonObject(rawText: String): String? {
    return extractFirstJsonObjectSlice(rawText)?.text
}

private data class JsonObjectSlice(
    val text: String,
    val start: Int,
    val endExclusive: Int,
)

private fun extractFirstJsonObjectSlice(rawText: String): JsonObjectSlice? {
    val start = rawText.indexOf('{')
    if (start == -1) return null
    return extractJsonObjectSliceAt(rawText, start)
}

private fun extractJsonObjectSliceAt(rawText: String, start: Int): JsonObjectSlice? {
    var depth = 0
    var inString = false
    var escaped = false
    for (index in start until rawText.length) {
        val char = rawText[index]
        if (inString) {
            if (escaped) {
                escaped = false
            } else if (char == '\\') {
                escaped = true
            } else if (char == '"') {
                inString = false
            }
            continue
        }
        when (char) {
            '"' -> inString = true
            '{' -> depth += 1
            '}' -> {
                depth -= 1
                if (depth == 0) {
                    return JsonObjectSlice(
                        text = rawText.substring(start, index + 1),
                        start = start,
                        endExclusive = index + 1,
                    )
                }
            }
        }
    }
    return null
}

private fun JsonObject.toNearMissPass1Output(): Pass1Output? {
    val extracted = extractNearMissPayload() ?: return null
    val options = extracted.optionsElement.toPass1Options() ?: return null
    val analysis = extracted.analysisElement.toAnalysis()
    return Pass1Output(
        analysis = analysis,
        options = options,
    )
}

private fun projectPass1DetachedOptions(
    rawText: String,
    stageUsed: String,
    json: Json,
    validator: SchemaValidator,
): ParseResult<Pass1Output> {
    val slice = extractFirstJsonObjectSlice(rawText) ?: return ParseResult(
        payload = null,
        stageUsed = "${stageUsed}_failed",
        errors = listOf("detached_options first JSON object was not found"),
    )
    if (rawText.substring(0, slice.start).isNotBlank()) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("detached_options content before root object is not allowed"),
        )
    }

    val root = try {
        json.parseToJsonElement(slice.text)
    } catch (error: SerializationException) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("detached_options root parse failed: ${error.message ?: "unknown"}"),
        )
    } catch (error: IllegalArgumentException) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("detached_options root parse failed: ${error.message ?: "unknown"}"),
        )
    }

    val rootObject = root as? JsonObject ?: return ParseResult(
        payload = null,
        stageUsed = "${stageUsed}_failed",
        errors = listOf("detached_options root must be a JSON object"),
    )
    val analysisElement = rootObject["analysis"] ?: return ParseResult(
        payload = null,
        stageUsed = "${stageUsed}_failed",
        errors = listOf("detached_options root object must contain analysis"),
    )

    val tail = rawText.substring(slice.endExclusive).trim()
    if (!tail.startsWith("[")) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("detached_options tail must be a JSON array"),
        )
    }
    val optionsElement = try {
        json.parseToJsonElement(tail)
    } catch (error: SerializationException) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("detached_options array parse failed: ${error.message ?: "unknown"}"),
        )
    } catch (error: IllegalArgumentException) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("detached_options array parse failed: ${error.message ?: "unknown"}"),
        )
    }
    val options = optionsElement.toPass1Options() ?: return ParseResult(
        payload = null,
        stageUsed = "${stageUsed}_failed",
        errors = listOf("detached_options array was not recognized"),
    )
    val projected = Pass1Output(
        analysis = analysisElement.toAnalysis(),
        options = options,
    )
    val validationErrors = validator.validatePass1(projected)
    if (validationErrors.isEmpty()) {
        return ParseResult(
            payload = projected,
            stageUsed = stageUsed,
        )
    }
    return ParseResult(
        payload = null,
        stageUsed = "${stageUsed}_failed",
        errors = validationErrors,
    )
}

private fun projectPass1StandaloneOptions(
    rawText: String,
    stageUsed: String,
    json: Json,
    validator: SchemaValidator,
): ParseResult<Pass1Output> {
    val objects = mutableListOf<JsonObject>()
    var cursor = 0
    while (cursor < rawText.length) {
        while (cursor < rawText.length && rawText[cursor].isWhitespace()) {
            cursor += 1
        }
        if (cursor >= rawText.length) {
            break
        }
        if (rawText[cursor] != '{') {
            return ParseResult(
                payload = null,
                stageUsed = "${stageUsed}_failed",
                errors = listOf("standalone_options expected JSON object at offset $cursor"),
            )
        }
        val slice = extractJsonObjectSliceAt(rawText, cursor) ?: return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("standalone_options object was truncated at offset $cursor"),
        )
        val element = try {
            json.parseToJsonElement(slice.text)
        } catch (error: SerializationException) {
            return ParseResult(
                payload = null,
                stageUsed = "${stageUsed}_failed",
                errors = listOf("standalone_options object parse failed: ${error.message ?: "unknown"}"),
            )
        } catch (error: IllegalArgumentException) {
            return ParseResult(
                payload = null,
                stageUsed = "${stageUsed}_failed",
                errors = listOf("standalone_options object parse failed: ${error.message ?: "unknown"}"),
            )
        }
        objects += element as? JsonObject ?: return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("standalone_options element must be a JSON object"),
        )
        cursor = slice.endExclusive
    }

    if (objects.size != 3) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("standalone_options must contain exactly 3 option objects"),
        )
    }
    val options = JsonArray(objects).toPass1Options() ?: return ParseResult(
        payload = null,
        stageUsed = "${stageUsed}_failed",
        errors = listOf("standalone_options objects were not recognized"),
    )
    val projected = Pass1Output(
        analysis = null.toAnalysis(),
        options = options,
    )
    val validationErrors = validator.validatePass1(projected)
    if (validationErrors.isEmpty()) {
        return ParseResult(
            payload = projected,
            stageUsed = stageUsed,
        )
    }
    return ParseResult(
        payload = null,
        stageUsed = "${stageUsed}_failed",
        errors = validationErrors,
    )
}

private fun projectPass1PlainReplyLines(
    rawText: String,
    stageUsed: String,
    validator: SchemaValidator,
): ParseResult<Pass1Output> {
    val lines = rawText
        .lineSequence()
        .map { it.trim() }
        .filter { it.isNotBlank() }
        .toList()
    if (lines.size != 3) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("plain_lines must contain exactly 3 non-empty reply lines"),
        )
    }
    val invalidLine = lines.firstOrNull { line ->
        line.length > 120 ||
            line.any { it == '{' || it == '}' || it == '[' || it == ']' || it == '"' } ||
            line.startsWith("-") ||
            line.matches(Regex("""^\d+[\.)]\s+.*"""))
    }
    if (invalidLine != null) {
        return ParseResult(
            payload = null,
            stageUsed = "${stageUsed}_failed",
            errors = listOf("plain_lines contains unsupported markup or JSON-like content"),
        )
    }
    val projected = Pass1Output(
        analysis = null.toAnalysis(),
        options = lines.map { reply ->
            Pass1Option(
                reply = reply,
                rationale = DEFAULT_OPTION_RATIONALE,
            )
        },
    )
    val validationErrors = validator.validatePass1(projected)
    if (validationErrors.isEmpty()) {
        return ParseResult(
            payload = projected,
            stageUsed = stageUsed,
        )
    }
    return ParseResult(
        payload = null,
        stageUsed = "${stageUsed}_failed",
        errors = validationErrors,
    )
}

private data class NearMissPayload(
    val analysisElement: JsonElement?,
    val optionsElement: JsonElement,
)

private fun JsonObject.extractNearMissPayload(): NearMissPayload? {
    val topLevelAnalysis = this["analysis"]
    this["options"]?.let { options ->
        if (options.canProjectToPass1Options()) {
            return NearMissPayload(
                analysisElement = topLevelAnalysis,
                optionsElement = options,
            )
        }
    }
    this["reply_options"]?.let { replyOptions ->
        if (replyOptions.canProjectToPass1Options()) {
            return NearMissPayload(
                analysisElement = topLevelAnalysis,
                optionsElement = replyOptions,
            )
        }
    }

    val pass1Output = this["pass_1_output"] ?: return null
    if (pass1Output.canProjectToPass1Options()) {
        return NearMissPayload(
            analysisElement = topLevelAnalysis,
            optionsElement = pass1Output,
        )
    }

    val pass1Object = pass1Output.singleNestedObjectOrNull() ?: return null
    val nestedAnalysis = topLevelAnalysis ?: pass1Object["analysis"]
    val nestedOptions = pass1Object["reply_options"] ?: pass1Object["options"] ?: return null
    if (!nestedOptions.canProjectToPass1Options()) return null
    return NearMissPayload(
        analysisElement = nestedAnalysis,
        optionsElement = nestedOptions,
    )
}

private fun JsonElement.canProjectToPass1Options(): Boolean {
    val array = this as? JsonArray ?: return false
    return array.all { candidate ->
        val option = candidate as? JsonObject ?: return@all false
        option.containsKey("reply") && option.containsKey("rationale")
    }
}

private fun JsonElement.singleNestedObjectOrNull(): JsonObject? {
    return when (this) {
        is JsonArray -> if (size == 1) this.firstOrNull() as? JsonObject else null
        is JsonObject -> this
        else -> null
    }
}

private fun JsonElement.toPass1Options(): List<Pass1Option>? {
    val array = this as? JsonArray ?: return null
    return array.mapNotNull { candidate ->
        val option = candidate as? JsonObject ?: return null
        val reply = option["reply"]?.stringLikeValue() ?: return null
        val rationale = option["rationale"]?.stringLikeValue()?.ifBlank {
            if (reply.isBlank()) "" else DEFAULT_OPTION_RATIONALE
        } ?: return null
        Pass1Option(
            reply = reply,
            rationale = rationale,
        )
    }
}

private fun JsonElement?.toAnalysis(): Analysis {
    if (this == null) {
        return Analysis(
            intent = DEFAULT_INTENT,
            moodUser = DEFAULT_MOOD_USER,
            moodOther = DEFAULT_MOOD_OTHER,
            userStyle = DEFAULT_USER_STYLE,
            otherStyle = DEFAULT_OTHER_STYLE,
            signalSummary = DEFAULT_SIGNAL_SUMMARY,
            confidence = DEFAULT_CONFIDENCE,
        )
    }

    if (this is JsonPrimitive) {
        return Analysis(
            intent = DEFAULT_INTENT,
            moodUser = DEFAULT_MOOD_USER,
            moodOther = DEFAULT_MOOD_OTHER,
            userStyle = DEFAULT_USER_STYLE,
            otherStyle = DEFAULT_OTHER_STYLE,
            signalSummary = stringLikeValue(),
            confidence = DEFAULT_CONFIDENCE,
        )
    }

    val analysis = this as? JsonObject ?: return Analysis(
        intent = DEFAULT_INTENT,
        moodUser = DEFAULT_MOOD_USER,
        moodOther = DEFAULT_MOOD_OTHER,
        userStyle = DEFAULT_USER_STYLE,
        otherStyle = DEFAULT_OTHER_STYLE,
        signalSummary = DEFAULT_SIGNAL_SUMMARY,
        confidence = DEFAULT_CONFIDENCE,
    )

    return Analysis(
        intent = analysis.requiredCanonicalOrDefault(
            primaryKey = "intent",
            defaultValue = DEFAULT_INTENT,
            canonicalNormalizer = ::normalizeIntent,
        ),
        moodUser = analysis.aliasBackfilledOrDefault(
            primaryKey = "mood_user",
            aliasKey = "user_tone",
            defaultValue = DEFAULT_MOOD_USER,
            allowedValues = ALLOWED_MOOD_USERS,
            canonicalNormalizer = ::normalizeMoodUser,
            aliasNormalizer = ::normalizeMoodUser,
        ),
        moodOther = analysis.aliasBackfilledOrDefault(
            primaryKey = "mood_other",
            aliasKey = "other_tone",
            defaultValue = DEFAULT_MOOD_OTHER,
            allowedValues = ALLOWED_MOOD_OTHERS,
            aliasNormalizer = ::normalizeMoodOther,
            canonicalNormalizer = ::normalizeMoodOther,
        ),
        userStyle = analysis.requiredCanonicalOrDefault(
            primaryKey = "user_style",
            defaultValue = DEFAULT_USER_STYLE,
            canonicalNormalizer = ::normalizeUserStyle,
        ),
        otherStyle = analysis.requiredCanonicalOrDefault(
            primaryKey = "other_style",
            defaultValue = DEFAULT_OTHER_STYLE,
            canonicalNormalizer = ::normalizeOtherStyle,
        ),
        signalSummary = analysis.requiredCanonicalOrDefault(
            primaryKey = "signal_summary",
            defaultValue = DEFAULT_SIGNAL_SUMMARY,
        ),
        confidence = analysis.confidenceOrDefault("confidence", DEFAULT_CONFIDENCE),
    )
}

private fun JsonObject.requiredCanonicalOrDefault(
    primaryKey: String,
    defaultValue: String,
    canonicalNormalizer: (String) -> String = { it },
): String {
    val canonical = stringField(primaryKey)
    if (canonical != null) {
        return canonicalNormalizer(canonical)
    }
    return defaultValue
}

private fun JsonObject.aliasBackfilledOrDefault(
    primaryKey: String,
    aliasKey: String,
    defaultValue: String,
    allowedValues: Set<String>,
    canonicalNormalizer: (String) -> String = { it },
    aliasNormalizer: (String) -> String = canonicalNormalizer,
): String {
    val canonical = stringField(primaryKey)
    if (canonical != null) {
        return canonicalNormalizer(canonical)
    }
    val alias = stringField(aliasKey)
    if (alias != null) {
        val normalizedAlias = aliasNormalizer(alias)
        if (normalizedAlias in allowedValues) {
            return normalizedAlias
        }
    }
    return defaultValue
}

private fun JsonObject.confidenceOrDefault(primaryKey: String, defaultValue: Double): Double {
    if (!containsKey(primaryKey)) return defaultValue
    return this[primaryKey].toDoubleLikeValue() ?: Double.NaN
}

private fun JsonObject.stringField(key: String): String? {
    if (!containsKey(key)) return null
    return this[key].stringLikeValue()
}

private fun JsonElement?.stringLikeValue(): String {
    return when (this) {
        null -> ""
        is JsonPrimitive -> if (this.toString() == "null") "" else this.content
        else -> this.toString()
    }
}

private fun JsonElement?.toDoubleLikeValue(): Double? {
    return when (this) {
        null -> null
        is JsonPrimitive -> if (this.toString() == "null") null else this.content.toDoubleOrNull()
        else -> null
    }
}

private fun normalizeIntent(value: String): String {
    return INTENT_ALIASES[value] ?: value
}

private fun normalizeMoodUser(value: String): String {
    return MOOD_USER_ALIASES[value] ?: value
}

private fun normalizeMoodOther(value: String): String {
    return MOOD_OTHER_ALIASES[value] ?: value
}

private fun normalizeUserStyle(value: String): String {
    return USER_STYLE_ALIASES[value] ?: value
}

private fun normalizeOtherStyle(value: String): String {
    return OTHER_STYLE_ALIASES[value] ?: value
}

private fun FinalOutput.toPass1Output(): Pass1Output {
    return Pass1Output(
        analysis = analysis,
        options = options.map { option ->
            Pass1Option(
                reply = option.reply,
                rationale = option.rationale,
            )
        },
    )
}

private fun FinalOutput.toPass2Output(): Pass2Output {
    return Pass2Output(
        options = options,
        bestOptionIndex = bestOptionIndex,
    )
}
