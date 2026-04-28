package com.datingassistant.benchmark

import android.content.Intent
import android.os.Bundle
import android.util.Log
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.LinearLayoutManager
import com.datingassistant.benchmark.core.AndroidDeviceProbe
import com.datingassistant.benchmark.core.AppPaths
import com.datingassistant.benchmark.core.BenchmarkEngine
import com.datingassistant.benchmark.core.BenchmarkPackLoader
import com.datingassistant.benchmark.core.DefaultBenchmarkRecorder
import com.datingassistant.benchmark.core.DefaultFallbackHandler
import com.datingassistant.benchmark.core.DefaultJsonParser
import com.datingassistant.benchmark.core.DefaultOutputMerger
import com.datingassistant.benchmark.core.DefaultRetryHandler
import com.datingassistant.benchmark.core.DefaultSchemaValidator
import com.datingassistant.benchmark.core.RuntimeSelection
import com.datingassistant.benchmark.core.RuntimeSelectionFactory
import com.datingassistant.benchmark.core.SessionStore
import com.datingassistant.benchmark.databinding.ActivityMainBinding
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json

class MainActivity : ComponentActivity() {
    private lateinit var binding: ActivityMainBinding
    private lateinit var adapter: BenchmarkCaseAdapter
    private lateinit var deviceProbe: AndroidDeviceProbe
    private lateinit var sessionStore: SessionStore
    private lateinit var benchmarkLoader: BenchmarkPackLoader

    private val json = Json {
        ignoreUnknownKeys = true
        prettyPrint = true
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        deviceProbe = AndroidDeviceProbe(this)
        sessionStore = SessionStore(this, json)
        benchmarkLoader = BenchmarkPackLoader(json)

        adapter = BenchmarkCaseAdapter()
        binding.resultsRecyclerView.layoutManager = LinearLayoutManager(this)
        binding.resultsRecyclerView.adapter = adapter

        binding.refreshButton.setOnClickListener { refreshUi() }
        binding.runButton.setOnClickListener { runBenchmark() }

        refreshUi()
        maybeAutorun(intent, source = "onCreate")
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        maybeAutorun(intent, source = "onNewIntent")
    }

    private fun refreshUi() {
        val device = deviceProbe.snapshotDevice()
        val packFile = AppPaths.benchmarkPackFile(this)
        val modelDir = AppPaths.modelDir(this)
        val runtimeSelection = runtimeSelection()
        val latestSession = sessionStore.readLatest()

        binding.deviceText.text = buildString {
            append("Device: ${device.manufacturer} ${device.model} (${device.device})\n")
            append("Android ${device.androidVersion} / SDK ${device.sdkInt} / ABI ${device.abi}\n")
            append("RAM: ${device.memTotalMb} MB | Battery: ${device.battery.levelPercent ?: "?"}% | Temp: ${device.battery.temperatureC ?: "?"} C")
        }
        binding.warningText.text = runtimeSelection.bannerText
        binding.runButton.text = if (runtimeSelection.modelFile != null) {
            getString(R.string.run_gguf_benchmark)
        } else {
            getString(R.string.run_mock_benchmark)
        }
        binding.packPathText.text = buildString {
            append("Benchmark pack path:\n${packFile.absolutePath}\nExists: ${packFile.exists()}\n\n")
            append("Runner: ${runtimeSelection.runnerLabel}\n")
            append("Model directory:\n${modelDir.absolutePath}\n")
            append("Model file: ${runtimeSelection.modelFile?.absolutePath ?: "No .gguf file found"}")
        }

        if (latestSession == null) {
            binding.sessionSummaryText.text = "No benchmark session exported yet."
            binding.sessionPathText.text = "Latest session path:\n${AppPaths.latestSessionFile(this).absolutePath}"
            adapter.submitList(emptyList())
        } else {
            binding.sessionSummaryText.text = buildString {
                append("Latest session: runner=${latestSession.runnerType}, valid_for_gate=${latestSession.validForPromotionGate}\n")
                if (latestSession.inProgress) {
                    append("progress=${latestSession.completedCases ?: 0}/${latestSession.totalCases ?: "?"}")
                    latestSession.currentCaseId?.let { currentCaseId ->
                        append(" | current_case=$currentCaseId")
                    }
                    append('\n')
                }
                append("parse_pass_rate=${formatDouble(latestSession.aggregate.parsePassRate)} | ")
                append("avg_first_token=${formatDouble(latestSession.aggregate.avgFirstTokenLatencyMs)} ms | ")
                append("avg_end_to_end=${formatDouble(latestSession.aggregate.avgEndToEndLatencyMs)} ms")
            }
            binding.sessionPathText.text = "Latest session path:\n${AppPaths.latestSessionFile(this).absolutePath}"
            adapter.submitList(latestSession.cases)
        }
    }

    private fun runBenchmark() {
        if (!binding.runButton.isEnabled) {
            Log.i("DatingBenchmark", "runBenchmark ignored because a session is already in progress.")
            return
        }
        val packFile = AppPaths.benchmarkPackFile(this)
        val runtimeSelection = runtimeSelection()
        if (!packFile.exists()) {
            Toast.makeText(this, "Benchmark pack file is missing. Push android_benchmark_requests.jsonl first.", Toast.LENGTH_LONG).show()
            refreshUi()
            return
        }

        binding.runButton.isEnabled = false
        binding.refreshButton.isEnabled = false
        binding.progressBar.isIndeterminate = true
        binding.statusText.text = "Running ${runtimeSelection.runnerLabel} benchmark session..."

        lifecycleScope.launch {
            try {
                withContext(Dispatchers.IO) { sessionStore.clearLatestProgress() }
                val requests = withContext(Dispatchers.IO) { benchmarkLoader.load(packFile) }
                val session = withContext(Dispatchers.Default) {
                    runtimeSelection.benchmarkEngine.run(requests, packFile.absolutePath)
                }
                val outFile = withContext(Dispatchers.IO) { sessionStore.writeLatest(session, appendProgress = false) }
                binding.statusText.text = "Benchmark session completed. Exported to ${outFile.absolutePath}"
                Log.i("DatingBenchmark", "Benchmark session exported to ${outFile.absolutePath}")
            } catch (error: Throwable) {
                binding.statusText.text = "Benchmark run failed: ${error.message}"
                Log.e("DatingBenchmark", "Benchmark run failed", error)
                Toast.makeText(this@MainActivity, error.message ?: "Unknown benchmark error", Toast.LENGTH_LONG).show()
            } finally {
                binding.progressBar.isIndeterminate = false
                binding.progressBar.progress = 100
                binding.runButton.isEnabled = true
                binding.refreshButton.isEnabled = true
                refreshUi()
            }
        }
    }

    private fun formatDouble(value: Double): String = String.format("%.2f", value)

    private fun maybeAutorun(triggerIntent: Intent?, source: String) {
        val intentRequested = triggerIntent?.getBooleanExtra("autorun", false) == true
        val flagFile = AppPaths.autorunFlagFile(this)
        val fileRequested = flagFile.exists()
        Log.i(
            "DatingBenchmark",
            "Autorun check from $source: intentRequested=$intentRequested fileRequested=$fileRequested",
        )
        if (!intentRequested && !fileRequested) {
            return
        }
        if (fileRequested) {
            flagFile.delete()
        }
        val runtimeSelection = runtimeSelection()
        binding.statusText.text = "Autorun requested from $source. Starting ${runtimeSelection.runnerLabel} benchmark..."
        runBenchmark()
    }

    private fun runtimeSelection(): RuntimeSelection = RuntimeSelectionFactory.create(
        context = this,
        json = json,
        checkpointWriter = { session -> sessionStore.writeLatest(session) },
    )
}
