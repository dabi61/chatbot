package com.datingassistant.benchmark

import com.datingassistant.benchmark.core.Analysis
import com.datingassistant.benchmark.core.BatterySnapshot
import com.datingassistant.benchmark.core.BenchmarkEngine
import com.datingassistant.benchmark.core.BenchmarkProgressStore
import com.datingassistant.benchmark.core.BenchmarkRequestRecord
import com.datingassistant.benchmark.core.DefaultBenchmarkRecorder
import com.datingassistant.benchmark.core.DefaultFallbackHandler
import com.datingassistant.benchmark.core.DefaultJsonParser
import com.datingassistant.benchmark.core.DefaultOutputMerger
import com.datingassistant.benchmark.core.DefaultRetryHandler
import com.datingassistant.benchmark.core.DefaultSchemaValidator
import com.datingassistant.benchmark.core.DeviceProbe
import com.datingassistant.benchmark.core.DeviceSnapshot
import com.datingassistant.benchmark.core.InferenceInput
import com.datingassistant.benchmark.core.ModelLoader
import com.datingassistant.benchmark.core.Pass1Option
import com.datingassistant.benchmark.core.Pass1Output
import com.datingassistant.benchmark.core.Pass1Runner
import com.datingassistant.benchmark.core.Pass2Runner
import com.datingassistant.benchmark.core.PromptFormatter
import com.datingassistant.benchmark.core.RawStageOutput
import com.datingassistant.benchmark.core.RetryHandler
import com.datingassistant.benchmark.core.StageTimeoutInterruptor
import com.datingassistant.benchmark.core.UserProfile
import com.datingassistant.benchmark.core.ConversationTurn
import com.datingassistant.benchmark.core.toProgressSnapshot
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.file.Files

class BenchmarkEngineTest {
    private val json = Json {
        ignoreUnknownKeys = true
        prettyPrint = true
    }

    @Test
    fun run_recordsControlledErrorAndContinues_whenCaseTimesOut() = runBlocking {
        val fakeClock = FakeElapsedClock()
        val engine = engine(
            pass1Runner = TimeoutOnSecondCasePass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            fakeClock = fakeClock,
            stageTimeoutMsFor = { 10L },
        )

        val session = engine.run(
            requests = listOf(
                request("ok_case"),
                request("slow_case"),
            ),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        assertEquals(2, session.cases.size)
        assertTrue(session.cases[0].parsePass)
        assertEquals("pass1_strict", session.cases[0].stageUsed)
        assertTrue(session.cases[1].controlledError)
        assertEquals("pass1_timeout", session.cases[1].stageUsed)
        assertTrue(session.cases[1].notes.contains("timed out"))
        assertEquals(PASS1_SYSTEM_PROMPT, session.cases[1].debug.pass1?.systemPrompt)
        assertEquals("pass1-user:slow_case", session.cases[1].debug.pass1?.userPrompt)
        assertEquals("", session.cases[1].debug.pass1?.rawText)
        assertTrue(session.cases[1].debug.pass1?.parseErrors?.single().orEmpty().contains("timed out"))
        assertEquals(0.5, session.aggregate.parsePassRate, 0.001)
        assertEquals(0.5, session.aggregate.controlledErrorRate, 0.001)
    }

    @Test
    fun run_recordsPass1Debug_whenPass1OnlySucceeds() = runBlocking {
        val engine = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
        )

        val session = engine.run(
            requests = listOf(request("pass_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val case = session.cases.single()
        assertTrue(case.parsePass)
        assertNotNull(case.debug.pass1)
        assertNull(case.debug.pass2)
        assertEquals(PASS1_SYSTEM_PROMPT, case.debug.pass1?.systemPrompt)
        assertEquals("pass1-user:pass_case", case.debug.pass1?.userPrompt)
        assertEquals(json.encodeToString(validPass1Output()), case.debug.pass1?.rawText)
        assertEquals(5L, case.debug.pass1?.firstTokenLatencyMs)
        assertEquals("strict", case.debug.pass1?.parseStageUsed)
        assertTrue(case.debug.pass1?.parseErrors?.isEmpty() == true)
    }

    @Test
    fun run_recordsPass1Debug_whenPass1ParseFails() = runBlocking {
        val engine = engine(
            pass1Runner = InvalidPass1Runner(),
            pass2Runner = NoopPass2Runner(),
        )

        val session = engine.run(
            requests = listOf(request("bad_pass1")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val case = session.cases.single()
        assertFalse(case.parsePass)
        assertTrue(case.replyOnlyFallbackUsed)
        assertEquals("""{"reply":"fallback only"}""", case.debug.pass1?.rawText)
        assertEquals("strict_failed", case.debug.pass1?.parseStageUsed)
        assertTrue(case.debug.pass1?.parseErrors?.isNotEmpty() == true)
        assertTrue(case.debug.pass1?.parseErrors?.first().orEmpty().contains("analysis"))
        assertNull(case.debug.pass2)
    }

    @Test
    fun run_recordsPass2DebugAndReformattedText_whenPass2ParseFails() = runBlocking {
        val engine = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = InvalidPass2Runner(),
            retryHandler = ReformattingRetryHandler("""{"reply":"reformatted fallback"}"""),
        )

        val session = engine.run(
            requests = listOf(request("bad_pass2", runtimeMode = "pass1_and_pass2")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val case = session.cases.single()
        assertFalse(case.parsePass)
        assertTrue(case.replyOnlyFallbackUsed)
        assertNotNull(case.debug.pass1)
        assertNotNull(case.debug.pass2)
        assertEquals(PASS2_SYSTEM_PROMPT, case.debug.pass2?.systemPrompt)
        assertEquals("pass2-user:bad_pass2", case.debug.pass2?.userPrompt)
        assertEquals("""{"reply":"pass2 raw"}""", case.debug.pass2?.rawText)
        assertEquals("strict_failed", case.debug.pass2?.parseStageUsed)
        assertTrue(case.debug.pass2?.parseErrors?.isNotEmpty() == true)
        assertEquals("""{"reply":"reformatted fallback"}""", case.debug.pass2?.reformattedText)
        assertEquals("reformatted fallback", case.replyPreview)
    }

    @Test
    fun run_emitsCheckpointSessions_withProgressAndCurrentCase() = runBlocking {
        val checkpoints = mutableListOf<com.datingassistant.benchmark.core.BenchmarkSession>()
        val engine = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            checkpointWriter = checkpoints::add,
        )

        val session = engine.run(
            requests = listOf(
                request("case_a"),
                request("case_b"),
            ),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        assertEquals(4, checkpoints.size)
        assertTrue(checkpoints[0].inProgress)
        assertEquals(0, checkpoints[0].completedCases)
        assertEquals(2, checkpoints[0].totalCases)
        assertEquals("case_a", checkpoints[0].currentCaseId)

        assertTrue(checkpoints[1].inProgress)
        assertEquals(1, checkpoints[1].completedCases)
        assertEquals("case_b", checkpoints[1].currentCaseId)
        assertEquals("case_a", checkpoints[1].cases.single().benchmarkRequestId)

        assertTrue(checkpoints[2].inProgress)
        assertEquals(2, checkpoints[2].completedCases)
        assertNull(checkpoints[2].currentCaseId)
        assertEquals(2, checkpoints[2].cases.size)

        assertFalse(checkpoints[3].inProgress)
        assertEquals(2, checkpoints[3].completedCases)
        assertNull(checkpoints[3].currentCaseId)
        assertEquals(session.cases, checkpoints[3].cases)
    }

    @Test
    fun progressSnapshot_mapsSessionProgressFields() = runBlocking {
        val engine = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
        )

        val session = engine.run(
            requests = listOf(
                request("case_a"),
                request("case_b"),
            ),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val snapshot = session.toProgressSnapshot(checkpointIndex = 7)

        assertEquals(7, snapshot.checkpointIndex)
        assertFalse(snapshot.inProgress)
        assertEquals(2, snapshot.completedCases)
        assertEquals(2, snapshot.totalCases)
        assertNull(snapshot.currentCaseId)
        assertNull(snapshot.currentRuntimeMode)
        assertEquals(2, snapshot.casesCount)
        assertEquals(session.progressUpdatedAtEpochMs, snapshot.updated)
        assertEquals(session.finishedAtEpochMs, snapshot.finishedAtEpochMs)
    }

    @Test
    fun progressStore_appendsSnapshotsInCheckpointOrder() = runBlocking {
        val progressFile = Files.createTempFile("benchmark_progress", ".json").toFile().apply {
            delete()
        }
        val progressStore = BenchmarkProgressStore(json)
        val engine = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            checkpointWriter = { session -> progressStore.append(progressFile, session) },
        )

        engine.run(
            requests = listOf(
                request("case_a"),
                request("case_b"),
            ),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val snapshots = progressStore.read(progressFile)
        assertEquals(listOf(1, 2, 3, 4), snapshots.map { it.checkpointIndex })
        assertEquals(listOf(0, 1, 2, 2), snapshots.map { it.completedCases })
        assertEquals(listOf("case_a", "case_b", null, null), snapshots.map { it.currentCaseId })
        assertEquals(2, snapshots.last().casesCount)
        assertFalse(snapshots.last().inProgress)
    }

    @Test
    fun run_appliesInterCaseCooldown_beforeNextCase() = runBlocking {
        val delayedMs = mutableListOf<Long>()
        val engine = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            interCaseCooldownMsFor = { 30_000L },
            delayMs = { delayedMs += it },
        )

        val session = engine.run(
            requests = listOf(
                request("case_a"),
                request("case_b"),
            ),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        assertEquals(listOf(30_000L), delayedMs)
        assertTrue(session.cases[0].notes.contains("inter_case_cooldown_ms=30000"))
        assertTrue(session.cases[0].notes.contains("before case_b"))
        assertFalse(session.cases[1].notes.contains("inter_case_cooldown_ms"))
    }

    @Test
    fun run_skipsThermalGuardWait_whenBatteryIsCool() = runBlocking {
        val delayedMs = mutableListOf<Long>()
        val engine = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            deviceProbe = SequenceBatteryDeviceProbe(
                snapshots = listOf(
                    batterySnapshot(30.0),
                    batterySnapshot(30.0),
                    batterySnapshot(30.0),
                ),
            ),
            delayMs = { delayedMs += it },
            interCaseCooldownMsFor = { 0L },
        )

        val session = engine.run(
            requests = listOf(request("cool_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        assertTrue(delayedMs.isEmpty())
        assertTrue(session.cases.single().parsePass)
        assertTrue(session.cases.single().debug.pass1?.parseErrors?.isEmpty() == true)
    }

    @Test
    fun run_waitsForThermalGuardBands_beforeStage() = runBlocking {
        val coolWaits = mutableListOf<Long>()
        val coolSession = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            deviceProbe = SequenceBatteryDeviceProbe(
                snapshots = listOf(
                    batterySnapshot(30.0),
                    batterySnapshot(42.1),
                    batterySnapshot(30.0),
                    batterySnapshot(30.0),
                ),
            ),
            delayMs = { coolWaits += it },
            interCaseCooldownMsFor = { 0L },
        ).run(
            requests = listOf(request("cool_wait_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val warmWaits = mutableListOf<Long>()
        val warmSession = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            deviceProbe = SequenceBatteryDeviceProbe(
                snapshots = listOf(
                    batterySnapshot(30.0),
                    batterySnapshot(43.7),
                    batterySnapshot(30.0),
                    batterySnapshot(30.0),
                ),
            ),
            delayMs = { warmWaits += it },
            interCaseCooldownMsFor = { 0L },
        ).run(
            requests = listOf(request("warm_wait_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val hotWaits = mutableListOf<Long>()
        val hotSession = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            deviceProbe = SequenceBatteryDeviceProbe(
                snapshots = listOf(
                    batterySnapshot(30.0),
                    batterySnapshot(44.6),
                    batterySnapshot(41.0),
                    batterySnapshot(30.0),
                    batterySnapshot(30.0),
                ),
            ),
            delayMs = { hotWaits += it },
            interCaseCooldownMsFor = { 0L },
        ).run(
            requests = listOf(request("hot_wait_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        assertEquals(listOf(10_000L), coolWaits)
        assertTrue(coolSession.cases.single().notes.contains("thermal_guard_wait_ms=10000"))

        assertEquals(listOf(30_000L), warmWaits)
        assertTrue(warmSession.cases.single().notes.contains("thermal_guard_wait_ms=30000"))

        assertEquals(listOf(60_000L), hotWaits)
        assertTrue(hotSession.cases.single().notes.contains("thermal_guard_wait_ms=60000"))
    }

    @Test
    fun run_abortsWhenThermalGuardRemainsHotForThreeWaits() = runBlocking {
        val delayedMs = mutableListOf<Long>()
        val engine = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = NoopPass2Runner(),
            deviceProbe = SequenceBatteryDeviceProbe(
                snapshots = listOf(
                    batterySnapshot(30.0),
                    batterySnapshot(44.8),
                    batterySnapshot(44.9),
                    batterySnapshot(45.0),
                    batterySnapshot(45.1),
                ),
            ),
            delayMs = { delayedMs += it },
            interCaseCooldownMsFor = { 0L },
        )

        val session = engine.run(
            requests = listOf(request("hot_abort_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val case = session.cases.single()
        assertEquals(listOf(60_000L, 60_000L, 60_000L), delayedMs)
        assertEquals("thermal_guard_abort", case.stageUsed)
        assertTrue(case.controlledError)
        assertTrue(case.notes.contains("thermal_guard_abort"))
        assertTrue(case.debug.pass1?.parseErrors?.any { it.contains("thermal_guard_abort") } == true)
    }

    @Test
    fun run_usesStageSpecificTimeouts_forPass1Pass2AndReformat() = runBlocking {
        val pass1Session = engine(
            pass1Runner = TimeoutPass1Runner(json, delayMs = 50L),
            pass2Runner = NoopPass2Runner(),
            stageTimeoutMsFor = { stageName ->
                when (stageName) {
                    "pass1" -> 10L
                    "pass2" -> 1_000L
                    else -> 1_000L
                }
            },
            interCaseCooldownMsFor = { 0L },
        ).run(
            requests = listOf(request("pass1_timeout_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val pass2Session = engine(
            pass1Runner = ValidPass1Runner(json),
            pass2Runner = TimeoutPass2Runner(delayMs = 50L),
            stageTimeoutMsFor = { stageName ->
                when (stageName) {
                    "pass2" -> 10L
                    else -> 1_000L
                }
            },
            interCaseCooldownMsFor = { 0L },
        ).run(
            requests = listOf(request("pass2_timeout_case", runtimeMode = "pass1_and_pass2")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val reformatSession = engine(
            pass1Runner = InvalidPass1Runner(),
            pass2Runner = NoopPass2Runner(),
            retryHandler = DelayedRetryHandler(delayMs = 50L, result = """{"reply":"fallback only"}"""),
            stageTimeoutMsFor = { stageName ->
                when {
                    stageName.endsWith("_reformat") -> 10L
                    else -> 1_000L
                }
            },
            interCaseCooldownMsFor = { 0L },
        ).run(
            requests = listOf(request("reformat_timeout_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        assertEquals("pass1_timeout", pass1Session.cases.single().stageUsed)
        assertEquals("pass2_timeout", pass2Session.cases.single().stageUsed)
        assertTrue(reformatSession.cases.single().notes.contains("pass1_reformat timed out after 10 ms"))
    }

    @Test
    fun run_interruptsStage_whenStageTimeouts() = runBlocking {
        val interruptedStages = mutableListOf<String>()
        val engine = engine(
            pass1Runner = TimeoutPass1Runner(json, delayMs = 100L),
            pass2Runner = NoopPass2Runner(),
            stageTimeoutMsFor = { stageName ->
                when (stageName) {
                    "pass1" -> 10L
                    else -> 1_000L
                }
            },
            stageTimeoutInterruptor = RecordingStageTimeoutInterruptor(interruptedStages),
            interCaseCooldownMsFor = { 0L },
        )

        val session = engine.run(
            requests = listOf(request("interrupt_pass1_timeout_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        assertEquals("pass1_timeout", session.cases.single().stageUsed)
        assertEquals(listOf("pass1"), interruptedStages)
    }

    @Test
    fun run_skipsPass1Reformat_whenDisabled() = runBlocking {
        val delayedMs = mutableListOf<Long>()
        val engine = engine(
            pass1Runner = InvalidPass1Runner(),
            pass2Runner = NoopPass2Runner(),
            retryHandler = DelayedRetryHandler(delayMs = 50L, result = """{"reply":"fallback only"}"""),
            stageTimeoutMsFor = { stageName ->
                when {
                    stageName.endsWith("_reformat") -> 10L
                    else -> 1_000L
                }
            },
            pass1ReformatEnabled = false,
            delayMs = { delayedMs += it },
            interCaseCooldownMsFor = { 0L },
        )

        val session = engine.run(
            requests = listOf(request("skip_pass1_reformat_case")),
            packPath = "/tmp/android_benchmark_requests.jsonl",
        )

        val case = session.cases.single()
        assertEquals("reply_only_fallback", case.stageUsed)
        assertTrue(delayedMs.isEmpty())
        assertFalse(case.notes.contains("pass1_reformat"))
        assertNull(case.debug.pass1?.reformattedText)
    }

    private fun engine(
        pass1Runner: Pass1Runner,
        pass2Runner: Pass2Runner,
        fakeClock: FakeElapsedClock = FakeElapsedClock(),
        retryHandler: RetryHandler = DefaultRetryHandler(),
        checkpointWriter: (com.datingassistant.benchmark.core.BenchmarkSession) -> Unit = {},
        stageTimeoutMsFor: (String) -> Long = { 10_000L },
        stageTimeoutInterruptor: StageTimeoutInterruptor? = null,
        interCaseCooldownMsFor: (BatterySnapshot) -> Long = { 0L },
        deviceProbe: DeviceProbe = FakeDeviceProbe(),
        pass1ReformatEnabled: Boolean = true,
        delayMs: suspend (Long) -> Unit = {},
    ): BenchmarkEngine {
        val parser = DefaultJsonParser(json, DefaultSchemaValidator())
        return BenchmarkEngine(
            modelLoader = FakeModelLoader(),
            promptFormatter = FakePromptFormatter(),
            pass1Runner = pass1Runner,
            pass2Runner = pass2Runner,
            jsonParser = parser,
            outputMerger = DefaultOutputMerger(),
            retryHandler = retryHandler,
            fallbackHandler = DefaultFallbackHandler(),
            benchmarkRecorder = DefaultBenchmarkRecorder(),
            deviceProbe = deviceProbe,
            checkpointWriter = checkpointWriter,
            stageTimeoutMsFor = stageTimeoutMsFor,
            stageTimeoutInterruptor = stageTimeoutInterruptor,
            interCaseCooldownMsFor = interCaseCooldownMsFor,
            pass1ReformatEnabled = pass1ReformatEnabled,
            delayMs = delayMs,
            elapsedRealtimeMs = fakeClock::next,
        )
    }

    private fun request(
        benchmarkRequestId: String,
        runtimeMode: String = "pass1_only",
    ): BenchmarkRequestRecord {
        return BenchmarkRequestRecord(
            benchmarkRequestId = benchmarkRequestId,
            runName = "sft_v1_schema_forced",
            sampleId = benchmarkRequestId,
            caseCategory = "ambiguous",
            sourceSplit = "test",
            runtimeMode = runtimeMode,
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
                    ConversationTurn(speaker = "other", text = "Chao ban"),
                ),
            ),
        )
    }
}

private class FakeModelLoader : ModelLoader {
    override val runnerType: String = "gguf_llama.cpp"
    override val promotedRunName: String? = null

    override suspend fun load(): Long = 25L
}

private class FakePromptFormatter : PromptFormatter {
    override fun pass1SystemPrompt(): String = PASS1_SYSTEM_PROMPT

    override fun formatPass1(request: BenchmarkRequestRecord): String = "pass1-user:${request.benchmarkRequestId}"

    override fun pass2SystemPrompt(): String = PASS2_SYSTEM_PROMPT

    override fun formatPass2(request: BenchmarkRequestRecord, pass1Output: Pass1Output): String = "pass2-user:${request.benchmarkRequestId}"
}

private class TimeoutOnSecondCasePass1Runner(
    private val json: Json,
) : Pass1Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord): RawStageOutput {
        if (request.benchmarkRequestId == "slow_case") {
            delay(50)
        }
        return RawStageOutput(
            rawText = json.encodeToString(validPass1Output()),
            firstTokenLatencyMs = 5L,
        )
    }
}

private class ValidPass1Runner(
    private val json: Json,
) : Pass1Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord): RawStageOutput {
        return RawStageOutput(
            rawText = json.encodeToString(validPass1Output()),
            firstTokenLatencyMs = 5L,
        )
    }
}

private class InvalidPass1Runner : Pass1Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord): RawStageOutput {
        return RawStageOutput(
            rawText = """{"reply":"fallback only"}""",
            firstTokenLatencyMs = 5L,
        )
    }
}

private class TimeoutPass1Runner(
    private val json: Json,
    private val delayMs: Long,
) : Pass1Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord): RawStageOutput {
        delay(delayMs)
        return RawStageOutput(
            rawText = json.encodeToString(validPass1Output()),
            firstTokenLatencyMs = 5L,
        )
    }
}

private class NoopPass2Runner : Pass2Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord, pass1Output: Pass1Output): RawStageOutput {
        return RawStageOutput(
            rawText = jsonPass2Stub,
            firstTokenLatencyMs = 5L,
        )
    }
}

private class TimeoutPass2Runner(
    private val delayMs: Long,
) : Pass2Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord, pass1Output: Pass1Output): RawStageOutput {
        delay(delayMs)
        return RawStageOutput(
            rawText = jsonPass2Stub,
            firstTokenLatencyMs = 5L,
        )
    }
}

private class InvalidPass2Runner : Pass2Runner {
    override suspend fun run(prompt: String, request: BenchmarkRequestRecord, pass1Output: Pass1Output): RawStageOutput {
        return RawStageOutput(
            rawText = """{"reply":"pass2 raw"}""",
            firstTokenLatencyMs = 7L,
        )
    }
}

private class ReformattingRetryHandler(
    private val reformatted: String,
) : RetryHandler {
    override suspend fun reformat(stageName: String, inputPrompt: String, rawText: String): String? = reformatted
}

private class DelayedRetryHandler(
    private val delayMs: Long,
    private val result: String,
) : RetryHandler {
    override suspend fun reformat(stageName: String, inputPrompt: String, rawText: String): String? {
        delay(delayMs)
        return result
    }
}

private class RecordingStageTimeoutInterruptor(
    private val interruptedStages: MutableList<String>,
) : StageTimeoutInterruptor {
    override fun interruptStage(stageName: String) {
        interruptedStages += stageName
    }
}

private class FakeDeviceProbe : DeviceProbe {
    override fun snapshotDevice(): DeviceSnapshot {
        return DeviceSnapshot(
            manufacturer = "Test",
            model = "Device",
            device = "test_device",
            androidVersion = "14",
            sdkInt = 34,
            abi = "arm64-v8a",
            memTotalMb = 8192,
            battery = snapshotBattery(),
        )
    }

    override fun snapshotBattery(): BatterySnapshot = BatterySnapshot(
        levelPercent = 80,
        temperatureC = 30.0,
        voltageMv = 4200,
    )

    override fun captureAppPssMb(): Int = 256
}

private class SequenceBatteryDeviceProbe(
    private val snapshots: List<BatterySnapshot>,
) : DeviceProbe {
    private var index = 0

    override fun snapshotDevice(): DeviceSnapshot {
        return DeviceSnapshot(
            manufacturer = "Test",
            model = "Device",
            device = "test_device",
            androidVersion = "14",
            sdkInt = 34,
            abi = "arm64-v8a",
            memTotalMb = 8192,
            battery = batterySnapshot(30.0),
        )
    }

    override fun snapshotBattery(): BatterySnapshot {
        val snapshot = snapshots.getOrElse(index) { snapshots.lastOrNull() ?: batterySnapshot(30.0) }
        index += 1
        return snapshot
    }

    override fun captureAppPssMb(): Int = 256
}

private class FakeElapsedClock {
    private var currentMs: Long = 0L

    fun next(): Long {
        currentMs += 5L
        return currentMs
    }
}

private fun validPass1Output(): Pass1Output {
    return Pass1Output(
        analysis = Analysis(
            intent = "reply_after_delay",
            moodUser = "slightly_anxious",
            moodOther = "light_and_receptive",
            userStyle = "friendly",
            otherStyle = "casual_and_easygoing",
            signalSummary = "Cuoc tro chuyen van on.",
            confidence = 0.8,
        ),
        options = listOf(
            Pass1Option(reply = "A", rationale = "ra"),
            Pass1Option(reply = "B", rationale = "rb"),
            Pass1Option(reply = "C", rationale = "rc"),
        ),
    )
}

private const val PASS1_SYSTEM_PROMPT = "system-pass1"
private const val PASS2_SYSTEM_PROMPT = "system-pass2"
private const val jsonPass2Stub = """{"options":[{"reply":"A","rationale":"ra","scores":{"relevance":8,"personal_fit":8,"naturalness":8,"tone_fit":8},"total_score":8.0},{"reply":"B","rationale":"rb","scores":{"relevance":8,"personal_fit":8,"naturalness":8,"tone_fit":8},"total_score":8.0},{"reply":"C","rationale":"rc","scores":{"relevance":8,"personal_fit":8,"naturalness":8,"tone_fit":8},"total_score":8.0}],"best_option_index":0}"""

private fun batterySnapshot(tempC: Double): BatterySnapshot = BatterySnapshot(
    levelPercent = 80,
    temperatureC = tempC,
    voltageMv = 4200,
)
