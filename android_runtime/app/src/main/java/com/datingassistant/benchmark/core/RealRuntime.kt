package com.datingassistant.benchmark.core

import android.content.Context
import android.os.SystemClock
import com.arm.aichat.AiChat
import com.arm.aichat.InferenceEngine
import kotlinx.coroutines.flow.filter
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.take
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.File

private const val PASS1_PREDICT_LENGTH = 64
private const val PASS2_PREDICT_LENGTH = 128
private const val REFORMAT_PREDICT_LENGTH = 256
private const val PASS1_PROMPT_ASSET = "pass_1_android_fast_v1.txt"
private const val PASS2_PROMPT_ASSET = "pass_2_android_fast_v1.txt"
private const val REFORMAT_PROMPT_ASSET = "reformat_json_v1.txt"

data class RuntimeSelection(
    val benchmarkEngine: BenchmarkEngine,
    val runnerLabel: String,
    val bannerText: String,
    val modelFile: File? = null,
    val promotedRunName: String? = null,
)

@Serializable
data class BenchmarkModelManifest(
    val runName: String? = null,
    val baseModel: String? = null,
    val quantization: String? = null,
    val promotionGateCandidate: Boolean = false,
)

object RuntimeSelectionFactory {
    fun create(
        context: Context,
        json: Json,
        checkpointWriter: (BenchmarkSession) -> Unit = {},
    ): RuntimeSelection {
        val modelFile = AppPaths.discoverModelFile(context)
        return if (modelFile != null) {
            buildGgufSelection(context, json, modelFile, checkpointWriter)
        } else {
            buildMockSelection(context, json, checkpointWriter)
        }
    }

    private fun buildMockSelection(
        context: Context,
        json: Json,
        checkpointWriter: (BenchmarkSession) -> Unit,
    ): RuntimeSelection {
        return RuntimeSelection(
            benchmarkEngine = BenchmarkEngine(
                modelLoader = MockModelLoader(),
                promptFormatter = DefaultPromptFormatter(json),
                pass1Runner = MockPass1Runner(json),
                pass2Runner = MockPass2Runner(json),
                jsonParser = DefaultJsonParser(json, DefaultSchemaValidator()),
                outputMerger = DefaultOutputMerger(),
                retryHandler = DefaultRetryHandler(),
                fallbackHandler = DefaultFallbackHandler(),
                benchmarkRecorder = DefaultBenchmarkRecorder(),
                deviceProbe = AndroidDeviceProbe(context),
                checkpointWriter = checkpointWriter,
            ),
            runnerLabel = "mock",
            bannerText = "No .gguf file was found in the app models directory. The app will keep using the mock runner until a real model is pushed.",
            modelFile = null,
        )
    }

    private fun buildGgufSelection(
        context: Context,
        json: Json,
        modelFile: File,
        checkpointWriter: (BenchmarkSession) -> Unit,
    ): RuntimeSelection {
        val promptStore = AssetPromptStore(context)
        val runtime = LlamaRuntimeController(context, modelFile)
        val manifest = loadModelManifest(context, json)
        val promotedRunName = manifest?.takeIf { it.promotionGateCandidate }?.runName
        return RuntimeSelection(
            benchmarkEngine = BenchmarkEngine(
                modelLoader = GgufModelLoader(runtime, promotedRunName),
                promptFormatter = DefaultPromptFormatter(
                    json = json,
                    pass1SystemPromptText = promptStore.pass1Prompt,
                    pass2SystemPromptText = promptStore.pass2Prompt,
                    compactPass1Input = true,
                    compactPass2Input = true,
                ),
                pass1Runner = GgufPass1Runner(runtime, promptStore),
                pass2Runner = GgufPass2Runner(runtime, promptStore),
                jsonParser = DefaultJsonParser(json, DefaultSchemaValidator()),
                outputMerger = DefaultOutputMerger(),
                retryHandler = ModelRetryHandler(runtime, promptStore),
                fallbackHandler = DefaultFallbackHandler(),
                benchmarkRecorder = DefaultBenchmarkRecorder(),
                deviceProbe = AndroidDeviceProbe(context),
                checkpointWriter = checkpointWriter,
                stageTimeoutInterruptor = runtime,
                pass1ReformatEnabled = false,
            ),
            runnerLabel = "gguf_llama.cpp",
            bannerText = if (promotedRunName != null) {
                "GGUF runner is active. Model manifest matches promoted run $promotedRunName."
            } else {
                "GGUF runner is active, but no benchmark_model_manifest.json marks this model as a promotion-gate candidate yet."
            },
            modelFile = modelFile,
            promotedRunName = promotedRunName,
        )
    }

    private fun loadModelManifest(context: Context, json: Json): BenchmarkModelManifest? {
        val file = AppPaths.modelManifestFile(context)
        if (!file.exists()) {
            return null
        }
        return runCatching {
            json.decodeFromString<BenchmarkModelManifest>(file.readText())
        }.getOrNull()
    }
}

private class AssetPromptStore(
    context: Context,
) {
    private val assets = context.assets
    private val cache = mutableMapOf<String, String>()

    val pass1Prompt: String
        get() = load(PASS1_PROMPT_ASSET)

    val pass2Prompt: String
        get() = load(PASS2_PROMPT_ASSET)

    val reformatPrompt: String
        get() = load(REFORMAT_PROMPT_ASSET)

    private fun load(assetName: String): String {
        return cache.getOrPut(assetName) {
            assets.open(assetName).bufferedReader(Charsets.UTF_8).use { reader ->
                reader.readText().trim()
            }
        }
    }
}

private class LlamaRuntimeController(
    context: Context,
    private val modelFile: File,
) : StageTimeoutInterruptor {
    private val appContext = context.applicationContext
    private val inferenceEngine by lazy { AiChat.getInferenceEngine(appContext) }

    suspend fun loadModel(): Long {
        val engine = inferenceEngine
        when (engine.state.value) {
            is InferenceEngine.State.ModelReady,
            is InferenceEngine.State.Error,
            -> engine.cleanUp()

            else -> Unit
        }
        awaitState(engine) { it is InferenceEngine.State.Initialized }
        val startedAt = SystemClock.elapsedRealtime()
        engine.loadModel(modelFile.absolutePath)
        return SystemClock.elapsedRealtime() - startedAt
    }

    suspend fun generate(
        systemPrompt: String,
        userPrompt: String,
        predictLength: Int = PASS1_PREDICT_LENGTH,
    ): RawStageOutput {
        val engine = inferenceEngine
        awaitState(engine) { it is InferenceEngine.State.ModelReady }
        engine.resetConversation()
        engine.setSystemPrompt(systemPrompt)

        val startedAt = SystemClock.elapsedRealtime()
        var firstTokenLatencyMs: Long? = null
        val rawText = StringBuilder()

        engine.sendUserPrompt(
            message = userPrompt,
            predictLength = predictLength,
        ).collect { token ->
            if (token.isEmpty()) return@collect
            if (firstTokenLatencyMs == null) {
                firstTokenLatencyMs = SystemClock.elapsedRealtime() - startedAt
            }
            rawText.append(token)
        }

        return RawStageOutput(
            rawText = rawText.toString().trim(),
            firstTokenLatencyMs = firstTokenLatencyMs ?: (SystemClock.elapsedRealtime() - startedAt),
        )
    }

    override fun interruptStage(stageName: String) {
        inferenceEngine.requestCancelGeneration()
    }

    private suspend fun awaitState(
        engine: InferenceEngine,
        predicate: (InferenceEngine.State) -> Boolean,
    ) {
        if (predicate(engine.state.value)) {
            return
        }
        engine.state
            .filter(predicate)
            .map { Unit }
            .take(1)
            .first()
    }
}

private class GgufModelLoader(
    private val runtime: LlamaRuntimeController,
    override val promotedRunName: String?,
) : ModelLoader {
    override val runnerType: String = "gguf_llama.cpp"

    override suspend fun load(): Long = runtime.loadModel()
}

private class GgufPass1Runner(
    private val runtime: LlamaRuntimeController,
    private val promptStore: AssetPromptStore,
) : Pass1Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord): RawStageOutput {
        return runtime.generate(
            systemPrompt = promptStore.pass1Prompt,
            userPrompt = prompt,
            predictLength = PASS1_PREDICT_LENGTH,
        )
    }
}

private class GgufPass2Runner(
    private val runtime: LlamaRuntimeController,
    private val promptStore: AssetPromptStore,
) : Pass2Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord, pass1Output: Pass1Output): RawStageOutput {
        return runtime.generate(
            systemPrompt = promptStore.pass2Prompt,
            userPrompt = prompt,
            predictLength = PASS2_PREDICT_LENGTH,
        )
    }
}

private class ModelRetryHandler(
    private val runtime: LlamaRuntimeController,
    private val promptStore: AssetPromptStore,
) : RetryHandler {
    override suspend fun reformat(stageName: String, inputPrompt: String, rawText: String): String? {
        if (stageName == "pass1") {
            return null
        }
        val userPrompt = when (stageName) {
            "pass2" -> buildPass2ReformatPrompt(inputPrompt, rawText)
            else -> return null
        }
        val output = runtime.generate(
            systemPrompt = promptStore.reformatPrompt,
            userPrompt = userPrompt,
            predictLength = REFORMAT_PREDICT_LENGTH,
        )
        return output.rawText.ifBlank { null }
    }
}

private fun buildPass1ReformatPrompt(inputPrompt: String, rawText: String): String {
    return """
Target contract: pass_1_output

Return exactly one valid JSON object with:
- analysis.intent
- analysis.mood_user
- analysis.mood_other
- analysis.user_style
- analysis.other_style
- analysis.signal_summary
- analysis.confidence
- options with exactly 3 items
- each option has only reply and rationale

Allowed values:
- analysis.intent: keep_conversation_alive, reply_after_delay, test_interest, recover_after_dry_reply, clarify_signal, light_flirt, respond_to_flirt, reengage_after_coldness, avoid_overinvesting, maintain_playful_tone
- analysis.mood_user: excited, hopeful, curious, neutral, slightly_anxious, confused, overthinking, guarded, playful, disappointed
- analysis.mood_other: warm, light_and_receptive, playful, polite_but_distant, ambiguous, dry, low_effort, engaged, inconsistent, neutral
- analysis.user_style: direct, friendly, playful, self_conscious_but_friendly, shy, low_texting_effort, expressive, careful, dry_humor, flirty_light
- analysis.other_style: casual_and_easygoing, short_replies, playful, engaged, formal, low_effort, attentive, inconsistent, reserved, warm_but_brief

Infer missing analysis fields cautiously from the original input and previous output.
If uncertain, fill the most conservative valid values from the allowed lists and never omit keys.
Do not add scores, total_score, or best_option_index.
If previous output uses `pass_1_output`, convert it to `options`.
Return complete JSON only.

Required analysis keys:
- intent
- mood_user
- mood_other
- user_style
- other_style
- signal_summary
- confidence

If uncertain, use these exact safe defaults:
- intent = clarify_signal
- mood_user = neutral
- mood_other = ambiguous
- user_style = friendly
- other_style = casual_and_easygoing
- signal_summary = "Tín hiệu còn chưa rõ, nên giữ nhịp nhẹ và tự nhiên."
- confidence = 0.5

Never use labels outside the allowed lists.

Example target shape:
{"analysis":{"intent":"clarify_signal","mood_user":"neutral","mood_other":"ambiguous","user_style":"friendly","other_style":"casual_and_easygoing","signal_summary":"Tín hiệu còn chưa rõ, nên giữ nhịp nhẹ và tự nhiên.","confidence":0.5},"options":[{"reply":"string","rationale":"string"},{"reply":"string","rationale":"string"},{"reply":"string","rationale":"string"}]}

Original input:
$inputPrompt

Previous output:
$rawText
""".trim()
}

private fun buildPass2ReformatPrompt(inputPrompt: String, rawText: String): String {
    return """
Target contract: pass_2_output

Return exactly one valid JSON object with:
- scores with exactly 3 items
- each score item has relevance, personal_fit, naturalness, tone_fit
- best_option_index

Rules:
- scores are integers 1..10
- do not repeat replies or rationales
- keep score order aligned with the 3 existing options from the original input
- best_option_index is 0, 1, or 2

Original input:
$inputPrompt

Previous output:
$rawText
""".trim()
}
