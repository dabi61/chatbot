package com.datingassistant.benchmark

import com.datingassistant.benchmark.core.BenchmarkSession
import java.io.File
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class BenchmarkSessionCompatibilityTest {
    private val json = Json {
        ignoreUnknownKeys = true
        prettyPrint = true
    }

    @Test
    fun decodeExistingSession_withoutDebugFields() {
        val fixture = locateFixture("runs/training/sft_v1_schema_forced/benchmark_session_oneplus9r_sft_v1_schema_forced_q4_full.json")
        val session = json.decodeFromString<BenchmarkSession>(fixture.readText())

        assertEquals("gguf_llama.cpp", session.runnerType)
        assertEquals(10, session.cases.size)
        assertNull(session.cases.first().debug.pass1)
        assertNull(session.cases.first().debug.pass2)
    }

    private fun locateFixture(relativePath: String): File {
        return generateSequence(File(System.getProperty("user.dir"))) { current ->
            current.parentFile
        }.map { candidateRoot ->
            File(candidateRoot, relativePath)
        }.firstOrNull { it.exists() }
            ?: throw IllegalStateException("Could not locate fixture $relativePath from ${System.getProperty("user.dir")}")
    }
}
