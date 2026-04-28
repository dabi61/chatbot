package com.datingassistant.benchmark.core

interface ModelLoader {
    val runnerType: String
    val promotedRunName: String?
    suspend fun load(): Long
}

interface DeviceProbe {
    fun snapshotDevice(): DeviceSnapshot
    fun snapshotBattery(): BatterySnapshot
    fun captureAppPssMb(): Int
}

interface PromptFormatter {
    fun pass1SystemPrompt(): String = ""
    fun formatPass1(request: BenchmarkRequestRecord): String
    fun pass2SystemPrompt(): String = ""
    fun formatPass2(request: BenchmarkRequestRecord, pass1Output: Pass1Output): String
}

data class RawStageOutput(
    val rawText: String,
    val firstTokenLatencyMs: Long,
)

interface Pass1Runner {
    suspend fun run(prompt: String, request: BenchmarkRequestRecord): RawStageOutput
}

interface Pass2Runner {
    suspend fun run(prompt: String, request: BenchmarkRequestRecord, pass1Output: Pass1Output): RawStageOutput
}

interface StageTimeoutInterruptor {
    fun interruptStage(stageName: String)
}

interface JsonParser {
    fun parsePass1(rawText: String): ParseResult<Pass1Output>
    fun parsePass2(rawText: String, pass1Output: Pass1Output? = null): ParseResult<Pass2Output>
}

interface SchemaValidator {
    fun validatePass1(output: Pass1Output): List<String>
    fun validatePass2(output: Pass2Output): List<String>
    fun validateFinal(output: FinalOutput): List<String>
}

interface OutputMerger {
    fun merge(pass1Output: Pass1Output, pass2Output: Pass2Output): FinalOutput
}

interface RetryHandler {
    suspend fun reformat(stageName: String, inputPrompt: String, rawText: String): String?
}

interface FallbackHandler {
    fun extractReplyFallback(rawText: String): ReplyOnlyFallback?
}

interface BenchmarkRecorder {
    fun buildAggregate(
        firstLoadTimeMs: Long,
        caseResults: List<BenchmarkCaseResult>,
        peakRamMb: Int,
        batteryStart: BatterySnapshot,
        batteryEnd: BatterySnapshot,
    ): BenchmarkAggregate
}
