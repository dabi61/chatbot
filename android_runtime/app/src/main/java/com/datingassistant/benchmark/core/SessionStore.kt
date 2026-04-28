package com.datingassistant.benchmark.core

import android.content.Context
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import java.io.File

class SessionStore(
    private val context: Context,
    private val json: Json,
) {
    private val progressStore = BenchmarkProgressStore(json)

    fun readLatest(): BenchmarkSession? {
        val file = AppPaths.latestSessionFile(context)
        if (!file.exists()) return null
        return json.decodeFromString<BenchmarkSession>(file.readText())
    }

    fun writeLatest(session: BenchmarkSession, appendProgress: Boolean = true): File {
        val file = AppPaths.latestSessionFile(context)
        file.parentFile?.mkdirs()
        file.writeText(json.encodeToString(session))
        if (appendProgress) {
            progressStore.append(AppPaths.latestProgressFile(context), session)
        }
        return file
    }

    fun clearLatestProgress() {
        progressStore.clear(AppPaths.latestProgressFile(context))
    }
}

class BenchmarkProgressStore(
    private val json: Json,
) {
    fun append(file: File, session: BenchmarkSession): List<BenchmarkProgressSnapshot> {
        val existing = read(file)
        val nextIndex = (existing.lastOrNull()?.checkpointIndex ?: existing.size) + 1
        val updated = existing + session.toProgressSnapshot(nextIndex)
        file.parentFile?.mkdirs()
        file.writeText(json.encodeToString(updated))
        return updated
    }

    fun read(file: File): List<BenchmarkProgressSnapshot> {
        if (!file.exists()) return emptyList()
        return json.decodeFromString<List<BenchmarkProgressSnapshot>>(file.readText())
    }

    fun clear(file: File) {
        if (file.exists()) {
            file.delete()
        }
    }
}
