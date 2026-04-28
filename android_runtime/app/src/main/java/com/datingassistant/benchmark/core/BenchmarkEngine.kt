package com.datingassistant.benchmark.core

import android.os.SystemClock
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.TimeoutCancellationException
import kotlinx.coroutines.withTimeout
import java.util.Locale
import java.util.concurrent.atomic.AtomicBoolean

private const val DEFAULT_STAGE_TIMEOUT_MS = 120_000L
private const val DEFAULT_PASS1_TIMEOUT_MS = 150_000L
private const val DEFAULT_PASS2_TIMEOUT_MS = 90_000L
private const val DEFAULT_REFORMAT_TIMEOUT_MS = 45_000L
private const val THERMAL_GUARD_COOL_TEMP_C = 42.0
private const val THERMAL_GUARD_WARM_TEMP_C = 43.5
private const val THERMAL_GUARD_HOT_TEMP_C = 44.5
private const val THERMAL_GUARD_COOL_WAIT_MS = 10_000L
private const val THERMAL_GUARD_WARM_WAIT_MS = 30_000L
private const val THERMAL_GUARD_HOT_WAIT_MS = 60_000L
private const val THERMAL_GUARD_MAX_HOT_WAITS = 3
private const val COOL_BATTERY_TEMP_C = 42.0
private const val WARM_BATTERY_TEMP_C = 43.5
private const val HOT_BATTERY_TEMP_C = 45.0
private const val COOL_INTER_CASE_COOLDOWN_MS = 5_000L
private const val WARM_INTER_CASE_COOLDOWN_MS = 15_000L
private const val HOT_INTER_CASE_COOLDOWN_MS = 30_000L
private const val VERY_HOT_INTER_CASE_COOLDOWN_MS = 60_000L

class BenchmarkEngine(
    private val modelLoader: ModelLoader,
    private val promptFormatter: PromptFormatter,
    private val pass1Runner: Pass1Runner,
    private val pass2Runner: Pass2Runner,
    private val jsonParser: JsonParser,
    private val outputMerger: OutputMerger,
    private val retryHandler: RetryHandler,
    private val fallbackHandler: FallbackHandler,
    private val benchmarkRecorder: BenchmarkRecorder,
    private val deviceProbe: DeviceProbe,
    private val checkpointWriter: (BenchmarkSession) -> Unit = {},
    private val stageTimeoutMsFor: (String) -> Long = ::defaultStageTimeoutMs,
    private val stageTimeoutInterruptor: StageTimeoutInterruptor? = null,
    private val interCaseCooldownMsFor: (BatterySnapshot) -> Long = ::defaultInterCaseCooldownMs,
    private val thermalGuardDecisionFor: (BatterySnapshot) -> ThermalGuardDecision = ::defaultThermalGuardDecision,
    private val pass1ReformatEnabled: Boolean = true,
    private val delayMs: suspend (Long) -> Unit = ::delay,
    private val elapsedRealtimeMs: () -> Long = SystemClock::elapsedRealtime,
) {
    private val stageWatchdogScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    suspend fun run(requests: List<BenchmarkRequestRecord>, packPath: String): BenchmarkSession {
        val deviceSnapshot = deviceProbe.snapshotDevice()
        val batteryStart = deviceProbe.snapshotBattery()
        val startedAt = System.currentTimeMillis()
        val firstLoadTimeMs = modelLoader.load()
        val runName = requests.firstOrNull()?.runName.orEmpty()
        val requestRunName = requests.firstOrNull()?.runName
        val validForPromotionGate = modelLoader.promotedRunName != null &&
            modelLoader.promotedRunName == requestRunName
        val successNote = if (validForPromotionGate) {
            "Runtime contract validated on-device with a real GGUF-backed runner."
        } else if (modelLoader.runnerType == "mock") {
            "Mock runner only; not promotion-gate data."
        } else {
            "Real GGUF runner loaded, but this model artifact is not tagged as the promoted benchmark checkpoint."
        }
        var peakRamMb = deviceProbe.captureAppPssMb()

        val caseResults = mutableListOf<BenchmarkCaseResult>()
        emitCheckpoint(
            runnerType = modelLoader.runnerType,
            validForPromotionGate = validForPromotionGate,
            runName = runName,
            deviceSnapshot = deviceSnapshot,
            batteryStart = batteryStart,
            batteryEnd = batteryStart,
            packPath = packPath,
            startedAt = startedAt,
            finishedAt = System.currentTimeMillis(),
            firstLoadTimeMs = firstLoadTimeMs,
            peakRamMb = peakRamMb,
            caseResults = caseResults,
            currentRequest = requests.firstOrNull(),
            currentCaseIndex = requests.indices.firstOrNull(),
            totalCases = requests.size,
            inProgress = requests.isNotEmpty(),
        )
        for ((index, request) in requests.withIndex()) {
            val caseStart = elapsedRealtimeMs()
            val caseResult = runCatching {
                runCase(request, caseStart, successNote)
            }.getOrElse { error ->
                when (error) {
                    is StageFailureException -> buildControlledErrorCase(
                        request = request,
                        caseStart = caseStart,
                        stageUsed = if (error.isTimeout) "${error.stageName}_timeout" else "${error.stageName}_runtime_error",
                        notes = error.message ?: "${error.stageName} failed",
                    )

                    else -> buildControlledErrorCase(
                        request = request,
                        caseStart = caseStart,
                        stageUsed = "case_runtime_error",
                        notes = error.message ?: "Unexpected benchmark case failure",
                    )
                }
            }

            val nextRequest = requests.getOrNull(index + 1)
            val batteryAfterCase = deviceProbe.snapshotBattery()
            val interCaseCooldownMs = if (nextRequest != null) {
                interCaseCooldownMsFor(batteryAfterCase).coerceAtLeast(0L)
            } else {
                0L
            }
            caseResults += annotateCooldown(caseResult, batteryAfterCase, interCaseCooldownMs, nextRequest)
            peakRamMb = maxOf(peakRamMb, deviceProbe.captureAppPssMb())
            emitCheckpoint(
                runnerType = modelLoader.runnerType,
                validForPromotionGate = validForPromotionGate,
                runName = runName,
                deviceSnapshot = deviceSnapshot,
                batteryStart = batteryStart,
                batteryEnd = batteryAfterCase,
                packPath = packPath,
                startedAt = startedAt,
                finishedAt = System.currentTimeMillis(),
                firstLoadTimeMs = firstLoadTimeMs,
                peakRamMb = peakRamMb,
                caseResults = caseResults,
                currentRequest = nextRequest,
                currentCaseIndex = nextRequest?.let { index + 1 },
                totalCases = requests.size,
                inProgress = true,
            )
            if (interCaseCooldownMs > 0L) {
                delayMs(interCaseCooldownMs)
            }
        }

        val batteryEnd = deviceProbe.snapshotBattery()
        val finishedAt = System.currentTimeMillis()
        val session = buildSession(
            runnerType = modelLoader.runnerType,
            validForPromotionGate = validForPromotionGate,
            runName = runName,
            deviceSnapshot = deviceSnapshot,
            batteryStart = batteryStart,
            batteryEnd = batteryEnd,
            packPath = packPath,
            startedAt = startedAt,
            finishedAt = finishedAt,
            firstLoadTimeMs = firstLoadTimeMs,
            peakRamMb = peakRamMb,
            caseResults = caseResults,
            currentRequest = null,
            currentCaseIndex = null,
            totalCases = requests.size,
            inProgress = false,
        )
        checkpointWriter(session)
        return session
    }

    private suspend fun runCase(
        request: BenchmarkRequestRecord,
        caseStart: Long,
        successNote: String,
    ): BenchmarkCaseResult {
        val pass1SystemPrompt = promptFormatter.pass1SystemPrompt()
        val pass1Prompt = promptFormatter.formatPass1(request)
        val pass1Stage = try {
            runStage("pass1") {
                pass1Runner.run(pass1Prompt, request)
            }
        } catch (error: ThermalGuardAbortException) {
            return buildControlledErrorCase(
                request = request,
                caseStart = caseStart,
                stageUsed = "thermal_guard_abort",
                notes = appendMessages(
                    "thermal guard aborted before pass1",
                    error.guardMessages,
                ),
                debug = BenchmarkCaseDebug(
                    pass1 = BenchmarkStageDebug(
                        systemPrompt = pass1SystemPrompt,
                        userPrompt = pass1Prompt,
                        parseErrors = error.guardMessages,
                    ),
                ),
            )
        } catch (error: StageFailureException) {
            return buildControlledErrorCase(
                request = request,
                caseStart = caseStart,
                stageUsed = if (error.isTimeout) "${error.stageName}_timeout" else "${error.stageName}_runtime_error",
                notes = appendMessages(
                    error.message ?: "${error.stageName} failed",
                    error.guardMessages,
                ),
                debug = BenchmarkCaseDebug(
                    pass1 = BenchmarkStageDebug(
                        systemPrompt = pass1SystemPrompt,
                        userPrompt = pass1Prompt,
                        parseErrors = combineMessages(
                            error.guardMessages,
                            listOf(error.message ?: "${error.stageName} failed"),
                        ),
                    ),
                ),
            )
        }
        val pass1Raw = pass1Stage.payload
        val pass1Parse = jsonParser.parsePass1(pass1Raw.rawText)
        val pass1ReformatAttempt = if (pass1Parse.payload == null && pass1ReformatEnabled) {
            try {
                attemptReformat("pass1", pass1Prompt, pass1Raw.rawText)
            } catch (error: ThermalGuardAbortException) {
                return buildControlledErrorCase(
                    request = request,
                    caseStart = caseStart,
                    stageUsed = "thermal_guard_abort",
                    notes = appendMessages(
                        "thermal guard aborted before pass1_reformat",
                        error.guardMessages,
                    ),
                    debug = BenchmarkCaseDebug(
                        pass1 = BenchmarkStageDebug(
                            systemPrompt = pass1SystemPrompt,
                            userPrompt = pass1Prompt,
                            rawText = pass1Raw.rawText,
                            firstTokenLatencyMs = pass1Raw.firstTokenLatencyMs,
                            parseStageUsed = pass1Parse.stageUsed,
                            parseErrors = combineMessages(
                                pass1Stage.guardMessages,
                                error.guardMessages,
                                pass1Parse.errors,
                            ),
                        ),
                    ),
                )
            }
        } else {
            ReformatAttempt()
        }
        val reparsedPass1 = pass1ReformatAttempt.text?.let(jsonParser::parsePass1)
        val effectivePass1Parse = when {
            reparsedPass1?.payload != null -> reparsedPass1.copy(stageUsed = "reformat_${reparsedPass1.stageUsed}")
            else -> pass1Parse
        }
        val pass1GuardMessages = combineMessages(
            pass1Stage.guardMessages,
            pass1ReformatAttempt.guardMessages,
        )
        val pass1Errors = buildList {
            addAll(pass1GuardMessages)
            addAll(pass1Parse.errors)
            addAll(pass1ReformatAttempt.errors)
            if (reparsedPass1?.payload == null) {
                addAll(reparsedPass1?.errors.orEmpty())
            }
        }.distinct()
        val pass1Debug = BenchmarkStageDebug(
            systemPrompt = pass1SystemPrompt,
            userPrompt = pass1Prompt,
            rawText = pass1Raw.rawText,
            firstTokenLatencyMs = pass1Raw.firstTokenLatencyMs,
            parseStageUsed = effectivePass1Parse.stageUsed,
            parseErrors = pass1Errors,
            reformattedText = pass1ReformatAttempt.text,
        )
        if (effectivePass1Parse.payload == null) {
            val fallback = fallbackHandler.extractReplyFallback(pass1ReformatAttempt.text ?: pass1Raw.rawText)
            return BenchmarkCaseResult(
                benchmarkRequestId = request.benchmarkRequestId,
                sampleId = request.sampleId,
                caseCategory = request.caseCategory,
                runtimeMode = request.runtimeMode,
                parsePass = false,
                replyOnlyFallbackUsed = fallback != null,
                controlledError = fallback == null,
                stageUsed = if (fallback != null) "reply_only_fallback" else effectivePass1Parse.stageUsed,
                firstTokenLatencyMs = pass1Raw.firstTokenLatencyMs,
                endToEndLatencyMs = elapsedRealtimeMs() - caseStart,
                replyPreview = fallback?.reply.orEmpty(),
                notes = appendMessages(
                    "Pass 1 parse failed",
                    pass1Errors,
                ),
                debug = BenchmarkCaseDebug(pass1 = pass1Debug),
            )
        }

        val pass1Payload = requireNotNull(effectivePass1Parse.payload)
        if (request.runtimeMode == "pass1_only") {
            return BenchmarkCaseResult(
                benchmarkRequestId = request.benchmarkRequestId,
                sampleId = request.sampleId,
                caseCategory = request.caseCategory,
                runtimeMode = request.runtimeMode,
                parsePass = true,
                replyOnlyFallbackUsed = false,
                controlledError = false,
                stageUsed = "pass1_${effectivePass1Parse.stageUsed}",
                firstTokenLatencyMs = pass1Raw.firstTokenLatencyMs,
                endToEndLatencyMs = elapsedRealtimeMs() - caseStart,
                replyPreview = pass1Payload.options.firstOrNull()?.reply.orEmpty(),
                notes = appendMessages(
                    "Pass 1 contract validated. $successNote",
                    pass1GuardMessages,
                ),
                debug = BenchmarkCaseDebug(pass1 = pass1Debug),
            )
        }

        val pass2SystemPrompt = promptFormatter.pass2SystemPrompt()
        val pass2Prompt = promptFormatter.formatPass2(request, pass1Payload)
        val pass2Stage = try {
            runStage("pass2") {
                pass2Runner.run(pass2Prompt, request, pass1Payload)
            }
        } catch (error: ThermalGuardAbortException) {
            return buildControlledErrorCase(
                request = request,
                caseStart = caseStart,
                stageUsed = "thermal_guard_abort",
                notes = appendMessages(
                    "thermal guard aborted before pass2",
                    error.guardMessages,
                ),
                debug = BenchmarkCaseDebug(
                    pass1 = pass1Debug,
                    pass2 = BenchmarkStageDebug(
                        systemPrompt = pass2SystemPrompt,
                        userPrompt = pass2Prompt,
                        parseErrors = error.guardMessages,
                    ),
                ),
            )
        } catch (error: StageFailureException) {
            return buildControlledErrorCase(
                request = request,
                caseStart = caseStart,
                stageUsed = if (error.isTimeout) "${error.stageName}_timeout" else "${error.stageName}_runtime_error",
                notes = appendMessages(
                    error.message ?: "${error.stageName} failed",
                    error.guardMessages,
                ),
                debug = BenchmarkCaseDebug(
                    pass1 = pass1Debug,
                    pass2 = BenchmarkStageDebug(
                        systemPrompt = pass2SystemPrompt,
                        userPrompt = pass2Prompt,
                        parseErrors = combineMessages(
                            error.guardMessages,
                            listOf(error.message ?: "${error.stageName} failed"),
                        ),
                    ),
                ),
            )
        }
        val pass2Raw = pass2Stage.payload
        val pass2Parse = jsonParser.parsePass2(pass2Raw.rawText, pass1Payload)
        val pass2ReformatAttempt = if (pass2Parse.payload == null) {
            try {
                attemptReformat("pass2", pass2Prompt, pass2Raw.rawText)
            } catch (error: ThermalGuardAbortException) {
                return buildControlledErrorCase(
                    request = request,
                    caseStart = caseStart,
                    stageUsed = "thermal_guard_abort",
                    notes = appendMessages(
                        "thermal guard aborted before pass2_reformat",
                        error.guardMessages,
                    ),
                    debug = BenchmarkCaseDebug(
                        pass1 = pass1Debug,
                        pass2 = BenchmarkStageDebug(
                            systemPrompt = pass2SystemPrompt,
                            userPrompt = pass2Prompt,
                            rawText = pass2Raw.rawText,
                            firstTokenLatencyMs = pass2Raw.firstTokenLatencyMs,
                            parseStageUsed = pass2Parse.stageUsed,
                            parseErrors = combineMessages(
                                pass2Stage.guardMessages,
                                error.guardMessages,
                                pass2Parse.errors,
                            ),
                        ),
                    ),
                )
            }
        } else {
            ReformatAttempt()
        }
        val reparsedPass2 = pass2ReformatAttempt.text?.let { reformatted ->
            jsonParser.parsePass2(reformatted, pass1Payload)
        }
        val effectivePass2Parse = when {
            reparsedPass2?.payload != null -> reparsedPass2.copy(stageUsed = "reformat_${reparsedPass2.stageUsed}")
            else -> pass2Parse
        }
        val pass2GuardMessages = combineMessages(
            pass2Stage.guardMessages,
            pass2ReformatAttempt.guardMessages,
        )
        val pass2Errors = buildList {
            addAll(pass2GuardMessages)
            addAll(pass2Parse.errors)
            addAll(pass2ReformatAttempt.errors)
            if (reparsedPass2?.payload == null) {
                addAll(reparsedPass2?.errors.orEmpty())
            }
        }.distinct()
        val pass2Debug = BenchmarkStageDebug(
            systemPrompt = pass2SystemPrompt,
            userPrompt = pass2Prompt,
            rawText = pass2Raw.rawText,
            firstTokenLatencyMs = pass2Raw.firstTokenLatencyMs,
            parseStageUsed = effectivePass2Parse.stageUsed,
            parseErrors = pass2Errors,
            reformattedText = pass2ReformatAttempt.text,
        )
        if (effectivePass2Parse.payload == null) {
            val fallback = fallbackHandler.extractReplyFallback(pass2ReformatAttempt.text ?: pass2Raw.rawText)
            return BenchmarkCaseResult(
                benchmarkRequestId = request.benchmarkRequestId,
                sampleId = request.sampleId,
                caseCategory = request.caseCategory,
                runtimeMode = request.runtimeMode,
                parsePass = false,
                replyOnlyFallbackUsed = fallback != null,
                controlledError = fallback == null,
                stageUsed = if (fallback != null) "reply_only_fallback" else effectivePass2Parse.stageUsed,
                firstTokenLatencyMs = pass1Raw.firstTokenLatencyMs,
                endToEndLatencyMs = elapsedRealtimeMs() - caseStart,
                replyPreview = fallback?.reply ?: pass1Payload.options.firstOrNull()?.reply.orEmpty(),
                notes = appendMessages(
                    "Pass 2 parse failed",
                    pass2Errors,
                ),
                debug = BenchmarkCaseDebug(
                    pass1 = pass1Debug,
                    pass2 = pass2Debug,
                ),
            )
        }

        val finalOutput = outputMerger.merge(pass1Payload, effectivePass2Parse.payload)
        return BenchmarkCaseResult(
            benchmarkRequestId = request.benchmarkRequestId,
            sampleId = request.sampleId,
            caseCategory = request.caseCategory,
            runtimeMode = request.runtimeMode,
            parsePass = true,
            replyOnlyFallbackUsed = false,
            controlledError = false,
            stageUsed = "pass1_${effectivePass1Parse.stageUsed}+pass2_${effectivePass2Parse.stageUsed}",
            firstTokenLatencyMs = pass1Raw.firstTokenLatencyMs,
            endToEndLatencyMs = elapsedRealtimeMs() - caseStart,
            replyPreview = finalOutput.options.getOrNull(finalOutput.bestOptionIndex)?.reply.orEmpty(),
            notes = appendMessages(
                "Pass 1, pass 2, and merge validated. $successNote",
                combineMessages(pass1GuardMessages, pass2GuardMessages),
            ),
            debug = BenchmarkCaseDebug(
                pass1 = pass1Debug,
                pass2 = pass2Debug,
            ),
        )
    }

    private suspend fun <T> runStage(stageName: String, block: suspend () -> T): GuardedStageOutput<T> {
        val guardMessages = applyThermalGuard(stageName)
        val timeoutMs = stageTimeoutMsFor(stageName).coerceAtLeast(1L)
        val timeoutInterruptTriggered = AtomicBoolean(false)
        val watchdogJob = stageWatchdogScope.launch {
            delay(timeoutMs)
            triggerStageTimeoutInterrupt(stageName, timeoutInterruptTriggered)
        }
        return try {
            withTimeout(timeoutMs) {
                GuardedStageOutput(
                    payload = block(),
                    guardMessages = guardMessages,
                )
            }
        } catch (error: TimeoutCancellationException) {
            triggerStageTimeoutInterrupt(stageName, timeoutInterruptTriggered)
            throw StageFailureException(
                stageName = stageName,
                isTimeout = true,
                details = "$stageName timed out after ${timeoutMs} ms",
                cause = error,
                guardMessages = guardMessages,
            )
        } catch (error: Throwable) {
            throw StageFailureException(
                stageName = stageName,
                isTimeout = false,
                details = "$stageName failed: ${error.message ?: error::class.java.simpleName}",
                cause = error,
                guardMessages = guardMessages,
            )
        } finally {
            watchdogJob.cancel()
        }
    }

    private fun triggerStageTimeoutInterrupt(stageName: String, timeoutInterruptTriggered: AtomicBoolean) {
        if (!timeoutInterruptTriggered.compareAndSet(false, true)) {
            return
        }
        runCatching {
            stageTimeoutInterruptor?.interruptStage(stageName)
        }
    }

    private fun buildControlledErrorCase(
        request: BenchmarkRequestRecord,
        caseStart: Long,
        stageUsed: String,
        notes: String,
        replyPreview: String = "",
        firstTokenLatencyMs: Long = elapsedRealtimeMs() - caseStart,
        debug: BenchmarkCaseDebug = BenchmarkCaseDebug(),
    ): BenchmarkCaseResult {
        val elapsed = elapsedRealtimeMs() - caseStart
        return BenchmarkCaseResult(
            benchmarkRequestId = request.benchmarkRequestId,
            sampleId = request.sampleId,
            caseCategory = request.caseCategory,
            runtimeMode = request.runtimeMode,
            parsePass = false,
            replyOnlyFallbackUsed = false,
            controlledError = true,
            stageUsed = stageUsed,
            firstTokenLatencyMs = firstTokenLatencyMs,
            endToEndLatencyMs = elapsed,
            replyPreview = replyPreview,
            notes = notes,
            debug = debug,
        )
    }

    private suspend fun attemptReformat(stageName: String, inputPrompt: String, rawText: String): ReformatAttempt {
        return try {
            val reformatStage = runStage("${stageName}_reformat") {
                retryHandler.reformat(stageName, inputPrompt, rawText)
            }
            ReformatAttempt(
                text = reformatStage.payload,
                guardMessages = reformatStage.guardMessages,
            )
        } catch (error: StageFailureException) {
            ReformatAttempt(
                errors = combineMessages(
                    error.guardMessages,
                    listOf(error.message ?: "${stageName}_reformat failed"),
                ),
                guardMessages = error.guardMessages,
            )
        }
    }

    private suspend fun applyThermalGuard(stageName: String): List<String> {
        val messages = mutableListOf<String>()
        var hotWaitCount = 0
        while (true) {
            val batterySnapshot = deviceProbe.snapshotBattery()
            val decision = thermalGuardDecisionFor(batterySnapshot)
            val temperatureC = batterySnapshot.temperatureC
            if (decision.waitMs <= 0L || temperatureC == null) {
                return messages
            }
            if (decision.abortIfRepeated && hotWaitCount >= THERMAL_GUARD_MAX_HOT_WAITS) {
                val abortMessage = buildThermalGuardAbortMessage(stageName, temperatureC, hotWaitCount)
                messages += abortMessage
                throw ThermalGuardAbortException(
                    stageName = stageName,
                    details = abortMessage,
                    guardMessages = messages.toList(),
                )
            }
            val waitMessage = buildThermalGuardWaitMessage(stageName, temperatureC, decision.waitMs)
            messages += waitMessage
            if (decision.abortIfRepeated) {
                hotWaitCount += 1
            }
            delayMs(decision.waitMs)
            if (!decision.abortIfRepeated) {
                return messages
            }
        }
    }

    private fun emitCheckpoint(
        runnerType: String,
        validForPromotionGate: Boolean,
        runName: String,
        deviceSnapshot: DeviceSnapshot,
        batteryStart: BatterySnapshot,
        batteryEnd: BatterySnapshot,
        packPath: String,
        startedAt: Long,
        finishedAt: Long,
        firstLoadTimeMs: Long,
        peakRamMb: Int,
        caseResults: List<BenchmarkCaseResult>,
        currentRequest: BenchmarkRequestRecord?,
        currentCaseIndex: Int?,
        totalCases: Int,
        inProgress: Boolean,
    ) {
        checkpointWriter(
            buildSession(
                runnerType = runnerType,
                validForPromotionGate = validForPromotionGate,
                runName = runName,
                deviceSnapshot = deviceSnapshot,
                batteryStart = batteryStart,
                batteryEnd = batteryEnd,
                packPath = packPath,
                startedAt = startedAt,
                finishedAt = finishedAt,
                firstLoadTimeMs = firstLoadTimeMs,
                peakRamMb = peakRamMb,
                caseResults = caseResults,
                currentRequest = currentRequest,
                currentCaseIndex = currentCaseIndex,
                totalCases = totalCases,
                inProgress = inProgress,
            ),
        )
    }

    private fun annotateCooldown(
        caseResult: BenchmarkCaseResult,
        batterySnapshot: BatterySnapshot,
        cooldownMs: Long,
        nextRequest: BenchmarkRequestRecord?,
    ): BenchmarkCaseResult {
        if (cooldownMs <= 0L || nextRequest == null) {
            return caseResult
        }
        val temperatureText = batterySnapshot.temperatureC?.let { formatTemperature(it) } ?: "unknown"
        return caseResult.copy(
            notes = appendMessages(
                caseResult.notes,
                listOf(
                    "inter_case_cooldown_ms=$cooldownMs before ${nextRequest.benchmarkRequestId} at battery_temp_c=$temperatureText",
                ),
            ),
        )
    }

    private fun buildSession(
        runnerType: String,
        validForPromotionGate: Boolean,
        runName: String,
        deviceSnapshot: DeviceSnapshot,
        batteryStart: BatterySnapshot,
        batteryEnd: BatterySnapshot,
        packPath: String,
        startedAt: Long,
        finishedAt: Long,
        firstLoadTimeMs: Long,
        peakRamMb: Int,
        caseResults: List<BenchmarkCaseResult>,
        currentRequest: BenchmarkRequestRecord?,
        currentCaseIndex: Int?,
        totalCases: Int,
        inProgress: Boolean,
    ): BenchmarkSession {
        val aggregate = benchmarkRecorder.buildAggregate(
            firstLoadTimeMs = firstLoadTimeMs,
            caseResults = caseResults,
            peakRamMb = peakRamMb,
            batteryStart = batteryStart,
            batteryEnd = batteryEnd,
        )
        return BenchmarkSession(
            runnerType = runnerType,
            validForPromotionGate = validForPromotionGate,
            runName = runName,
            device = deviceSnapshot,
            batteryStart = batteryStart,
            batteryEnd = batteryEnd,
            packPath = packPath,
            startedAtEpochMs = startedAt,
            finishedAtEpochMs = finishedAt,
            aggregate = aggregate,
            cases = caseResults.toList(),
            inProgress = inProgress,
            completedCases = caseResults.size,
            totalCases = totalCases,
            currentCaseIndex = currentCaseIndex,
            currentCaseId = currentRequest?.benchmarkRequestId,
            currentCaseCategory = currentRequest?.caseCategory,
            currentRuntimeMode = currentRequest?.runtimeMode,
            progressUpdatedAtEpochMs = System.currentTimeMillis(),
        )
    }
}

private fun defaultInterCaseCooldownMs(batterySnapshot: BatterySnapshot): Long {
    val temperatureC = batterySnapshot.temperatureC ?: return 0L
    return when {
        temperatureC >= HOT_BATTERY_TEMP_C -> VERY_HOT_INTER_CASE_COOLDOWN_MS
        temperatureC >= WARM_BATTERY_TEMP_C -> HOT_INTER_CASE_COOLDOWN_MS
        temperatureC >= COOL_BATTERY_TEMP_C -> WARM_INTER_CASE_COOLDOWN_MS
        else -> COOL_INTER_CASE_COOLDOWN_MS
    }
}

private fun defaultStageTimeoutMs(stageName: String): Long {
    return when {
        stageName == "pass1" -> DEFAULT_PASS1_TIMEOUT_MS
        stageName == "pass2" -> DEFAULT_PASS2_TIMEOUT_MS
        stageName.endsWith("_reformat") -> DEFAULT_REFORMAT_TIMEOUT_MS
        else -> DEFAULT_STAGE_TIMEOUT_MS
    }
}

private fun defaultThermalGuardDecision(batterySnapshot: BatterySnapshot): ThermalGuardDecision {
    val temperatureC = batterySnapshot.temperatureC ?: return ThermalGuardDecision()
    return when {
        temperatureC >= THERMAL_GUARD_HOT_TEMP_C -> ThermalGuardDecision(
            waitMs = THERMAL_GUARD_HOT_WAIT_MS,
            abortIfRepeated = true,
        )

        temperatureC >= THERMAL_GUARD_WARM_TEMP_C -> ThermalGuardDecision(waitMs = THERMAL_GUARD_WARM_WAIT_MS)
        temperatureC >= THERMAL_GUARD_COOL_TEMP_C -> ThermalGuardDecision(waitMs = THERMAL_GUARD_COOL_WAIT_MS)
        else -> ThermalGuardDecision()
    }
}

private fun buildThermalGuardWaitMessage(stageName: String, temperatureC: Double, waitMs: Long): String {
    return "thermal_guard_wait_ms=$waitMs at battery_temp_c=${formatTemperature(temperatureC)} before $stageName"
}

private fun buildThermalGuardAbortMessage(stageName: String, temperatureC: Double, hotWaitCount: Int): String {
    return "thermal_guard_abort after $hotWaitCount waits before $stageName at battery_temp_c=${formatTemperature(temperatureC)}"
}

private fun combineMessages(vararg groups: List<String>): List<String> {
    return groups
        .flatMap { it }
        .map { it.trim() }
        .filter { it.isNotEmpty() }
        .distinct()
}

private fun appendMessages(base: String, extraMessages: List<String>): String {
    return buildList {
        if (base.isNotBlank()) {
            add(base)
        }
        addAll(extraMessages.filter { it.isNotBlank() })
    }.joinToString(" | ")
}

private fun formatTemperature(temperatureC: Double): String = String.format(Locale.US, "%.1f", temperatureC)

data class ThermalGuardDecision(
    val waitMs: Long = 0L,
    val abortIfRepeated: Boolean = false,
)

private data class GuardedStageOutput<T>(
    val payload: T,
    val guardMessages: List<String> = emptyList(),
)

private class ThermalGuardAbortException(
    val stageName: String,
    details: String,
    val guardMessages: List<String>,
) : RuntimeException(details)

private class StageFailureException(
    val stageName: String,
    val isTimeout: Boolean,
    details: String,
    cause: Throwable,
    val guardMessages: List<String> = emptyList(),
) : RuntimeException(details, cause)

private data class ReformatAttempt(
    val text: String? = null,
    val guardMessages: List<String> = emptyList(),
    val errors: List<String> = emptyList(),
)
