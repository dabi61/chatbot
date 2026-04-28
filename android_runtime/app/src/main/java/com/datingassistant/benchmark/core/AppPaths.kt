package com.datingassistant.benchmark.core

import android.content.Context
import java.io.File

object AppPaths {
    private const val BENCHMARK_DIR_NAME = "benchmark"
    private const val MODEL_DIR_NAME = "models"
    private const val PACK_FILE_NAME = "android_benchmark_requests.jsonl"
    private const val SESSION_FILE_NAME = "benchmark_session_latest.json"
    private const val PROGRESS_FILE_NAME = "benchmark_progress_latest.json"
    private const val MODEL_MANIFEST_FILE_NAME = "benchmark_model_manifest.json"
    private const val AUTORUN_FLAG_FILE_NAME = "benchmark_autorun.flag"

    fun benchmarkDir(context: Context): File {
        val baseDir = requireNotNull(context.getExternalFilesDir(null)) {
            "External files directory is unavailable"
        }
        return File(baseDir, BENCHMARK_DIR_NAME).apply { mkdirs() }
    }

    fun benchmarkPackFile(context: Context): File = File(benchmarkDir(context), PACK_FILE_NAME)

    fun latestSessionFile(context: Context): File = File(benchmarkDir(context), SESSION_FILE_NAME)

    fun latestProgressFile(context: Context): File = File(benchmarkDir(context), PROGRESS_FILE_NAME)

    fun autorunFlagFile(context: Context): File = File(benchmarkDir(context), AUTORUN_FLAG_FILE_NAME)

    fun modelDir(context: Context): File {
        val baseDir = requireNotNull(context.getExternalFilesDir(null)) {
            "External files directory is unavailable"
        }
        return File(baseDir, MODEL_DIR_NAME).apply { mkdirs() }
    }

    fun discoverModelFile(context: Context): File? {
        return modelDir(context)
            .listFiles()
            ?.filter { it.isFile && it.extension.equals("gguf", ignoreCase = true) }
            ?.sortedBy { it.name.lowercase() }
            ?.firstOrNull()
    }

    fun modelManifestFile(context: Context): File = File(modelDir(context), MODEL_MANIFEST_FILE_NAME)
}
