package com.datingassistant.benchmark.core

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class BenchmarkRequestRecord(
    @SerialName("benchmark_request_id") val benchmarkRequestId: String,
    @SerialName("run_name") val runName: String,
    @SerialName("sample_id") val sampleId: String,
    @SerialName("case_category") val caseCategory: String,
    @SerialName("source_split") val sourceSplit: String,
    @SerialName("runtime_mode") val runtimeMode: String,
    val input: InferenceInput,
)

@Serializable
data class InferenceInput(
    val task: String,
    @SerialName("user_profile") val userProfile: UserProfile,
    @SerialName("conversation_history") val conversationHistory: List<ConversationTurn>,
)

@Serializable
data class UserProfile(
    @SerialName("preferred_reply_length") val preferredReplyLength: String,
    @SerialName("humor_preference") val humorPreference: String,
    @SerialName("tone_preference") val tonePreference: String,
    val dislikes: List<String> = emptyList(),
    @SerialName("conversation_goal") val conversationGoal: String = "keep_chat_natural",
)

@Serializable
data class ConversationTurn(
    val speaker: String,
    val text: String,
    @SerialName("relative_timestamp") val relativeTimestamp: String? = null,
)

@Serializable
data class Analysis(
    val intent: String,
    @SerialName("mood_user") val moodUser: String,
    @SerialName("mood_other") val moodOther: String,
    @SerialName("user_style") val userStyle: String,
    @SerialName("other_style") val otherStyle: String,
    @SerialName("signal_summary") val signalSummary: String,
    val confidence: Double,
)

@Serializable
data class Pass1Option(
    val reply: String,
    val rationale: String,
)

@Serializable
data class Pass1Output(
    val analysis: Analysis,
    val options: List<Pass1Option>,
)

@Serializable
data class ScoreBundle(
    val relevance: Int,
    @SerialName("personal_fit") val personalFit: Int,
    val naturalness: Int,
    @SerialName("tone_fit") val toneFit: Int,
)

@Serializable
data class RankedOption(
    val reply: String,
    val rationale: String,
    val scores: ScoreBundle,
    @SerialName("total_score") val totalScore: Double,
)

@Serializable
data class Pass2Output(
    val options: List<RankedOption>,
    @SerialName("best_option_index") val bestOptionIndex: Int,
)

@Serializable
data class FinalOutput(
    val analysis: Analysis,
    val options: List<RankedOption>,
    @SerialName("best_option_index") val bestOptionIndex: Int,
)

@Serializable
data class ReplyOnlyFallback(
    val reply: String,
    val source: String = "fallback",
    val reason: String = "parse_failure",
)

data class ParseResult<T>(
    val payload: T? = null,
    val stageUsed: String,
    val errors: List<String> = emptyList(),
)

@Serializable
data class BatterySnapshot(
    @SerialName("level_percent") val levelPercent: Int?,
    @SerialName("temperature_c") val temperatureC: Double?,
    @SerialName("voltage_mv") val voltageMv: Int?,
)

@Serializable
data class DeviceSnapshot(
    val manufacturer: String,
    val model: String,
    val device: String,
    @SerialName("android_version") val androidVersion: String,
    @SerialName("sdk_int") val sdkInt: Int,
    val abi: String,
    @SerialName("mem_total_mb") val memTotalMb: Int,
    val battery: BatterySnapshot,
)

@Serializable
data class BenchmarkCaseResult(
    @SerialName("benchmark_request_id") val benchmarkRequestId: String,
    @SerialName("sample_id") val sampleId: String,
    @SerialName("case_category") val caseCategory: String,
    @SerialName("runtime_mode") val runtimeMode: String,
    @SerialName("parse_pass") val parsePass: Boolean,
    @SerialName("reply_only_fallback_used") val replyOnlyFallbackUsed: Boolean,
    @SerialName("controlled_error") val controlledError: Boolean,
    @SerialName("stage_used") val stageUsed: String,
    @SerialName("first_token_latency_ms") val firstTokenLatencyMs: Long,
    @SerialName("end_to_end_latency_ms") val endToEndLatencyMs: Long,
    @SerialName("reply_preview") val replyPreview: String,
    val notes: String,
    val debug: BenchmarkCaseDebug = BenchmarkCaseDebug(),
)

@Serializable
data class BenchmarkStageDebug(
    @SerialName("system_prompt") val systemPrompt: String = "",
    @SerialName("user_prompt") val userPrompt: String = "",
    @SerialName("raw_text") val rawText: String = "",
    @SerialName("first_token_latency_ms") val firstTokenLatencyMs: Long? = null,
    @SerialName("parse_stage_used") val parseStageUsed: String? = null,
    @SerialName("parse_errors") val parseErrors: List<String> = emptyList(),
    @SerialName("reformatted_text") val reformattedText: String? = null,
)

@Serializable
data class BenchmarkCaseDebug(
    val pass1: BenchmarkStageDebug? = null,
    val pass2: BenchmarkStageDebug? = null,
)

@Serializable
data class BenchmarkAggregate(
    @SerialName("first_load_time_ms") val firstLoadTimeMs: Long,
    @SerialName("parse_pass_rate") val parsePassRate: Double,
    @SerialName("reply_only_fallback_rate") val replyOnlyFallbackRate: Double,
    @SerialName("controlled_error_rate") val controlledErrorRate: Double,
    @SerialName("avg_first_token_latency_ms") val avgFirstTokenLatencyMs: Double,
    @SerialName("avg_end_to_end_latency_ms") val avgEndToEndLatencyMs: Double,
    @SerialName("peak_ram_mb") val peakRamMb: Int,
    @SerialName("battery_delta_percent") val batteryDeltaPercent: Double?,
    @SerialName("temperature_delta_c") val temperatureDeltaC: Double?,
)

@Serializable
data class BenchmarkSession(
    @SerialName("runner_type") val runnerType: String,
    @SerialName("valid_for_promotion_gate") val validForPromotionGate: Boolean,
    @SerialName("run_name") val runName: String,
    val device: DeviceSnapshot,
    @SerialName("battery_start") val batteryStart: BatterySnapshot,
    @SerialName("battery_end") val batteryEnd: BatterySnapshot,
    @SerialName("pack_path") val packPath: String,
    @SerialName("started_at_epoch_ms") val startedAtEpochMs: Long,
    @SerialName("finished_at_epoch_ms") val finishedAtEpochMs: Long,
    val aggregate: BenchmarkAggregate,
    val cases: List<BenchmarkCaseResult>,
    @SerialName("in_progress") val inProgress: Boolean = false,
    @SerialName("completed_cases") val completedCases: Int? = null,
    @SerialName("total_cases") val totalCases: Int? = null,
    @SerialName("current_case_index") val currentCaseIndex: Int? = null,
    @SerialName("current_case_id") val currentCaseId: String? = null,
    @SerialName("current_case_category") val currentCaseCategory: String? = null,
    @SerialName("current_runtime_mode") val currentRuntimeMode: String? = null,
    @SerialName("progress_updated_at_epoch_ms") val progressUpdatedAtEpochMs: Long? = null,
)

@Serializable
data class BenchmarkProgressSnapshot(
    @SerialName("checkpoint_index") val checkpointIndex: Int,
    @SerialName("in_progress") val inProgress: Boolean,
    @SerialName("completed_cases") val completedCases: Int?,
    @SerialName("total_cases") val totalCases: Int?,
    @SerialName("current_case_id") val currentCaseId: String?,
    @SerialName("current_runtime_mode") val currentRuntimeMode: String?,
    @SerialName("cases_count") val casesCount: Int,
    val updated: Long?,
    @SerialName("finished_at_epoch_ms") val finishedAtEpochMs: Long,
)

fun BenchmarkSession.toProgressSnapshot(checkpointIndex: Int): BenchmarkProgressSnapshot {
    return BenchmarkProgressSnapshot(
        checkpointIndex = checkpointIndex,
        inProgress = inProgress,
        completedCases = completedCases,
        totalCases = totalCases,
        currentCaseId = currentCaseId,
        currentRuntimeMode = currentRuntimeMode,
        casesCount = cases.size,
        updated = progressUpdatedAtEpochMs ?: finishedAtEpochMs,
        finishedAtEpochMs = finishedAtEpochMs,
    )
}

fun computeTotalScore(scores: ScoreBundle): Double {
    val total = (0.35 * scores.relevance) +
        (0.30 * scores.personalFit) +
        (0.25 * scores.naturalness) +
        (0.10 * scores.toneFit)
    return kotlin.math.round(total * 100.0) / 100.0
}
