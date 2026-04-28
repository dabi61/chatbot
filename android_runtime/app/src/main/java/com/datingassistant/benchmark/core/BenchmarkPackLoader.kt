package com.datingassistant.benchmark.core

import kotlinx.serialization.json.Json
import java.io.File

class BenchmarkPackLoader(
    private val json: Json,
) {
    fun load(file: File): List<BenchmarkRequestRecord> {
        require(file.exists()) { "Benchmark pack not found: ${file.absolutePath}" }
        return file.readLines(Charsets.UTF_8)
            .map { it.trim().trimStart('\uFEFF') }
            .filter { it.isNotEmpty() }
            .map { json.decodeFromString<BenchmarkRequestRecord>(it) }
    }
}
