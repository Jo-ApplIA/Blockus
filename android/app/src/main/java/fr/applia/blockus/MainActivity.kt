package fr.applia.blockus

import android.graphics.Color
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.setPadding
import androidx.lifecycle.lifecycleScope
import ai.nobodywho.Chat
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class MainActivity : AppCompatActivity() {
    private val modelRef = "hf:NobodyWho/Qwen_Qwen3-0.6B-GGUF:Q4_K_M"
    private val systemPrompt = """
        Tu es Blockus Mobile, un assistant IA local.
        Réponds en français, de façon claire, utile et concise.
        L'inférence se fait sur l'appareil : aucun serveur distant n'est nécessaire.
        Aide à comprendre, coder, raisonner et apprendre sans prétendre être humain.
    """.trimIndent()

    private lateinit var transcript: LinearLayout
    private lateinit var input: EditText
    private lateinit var send: Button
    private lateinit var status: TextView
    private lateinit var progress: ProgressBar
    private var chat: Chat? = null
    private var generationJob: Job? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        buildUi()
    }

    private fun buildUi() {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(16, 17, 20))
        }

        val header = TextView(this).apply {
            text = "BLOCKUS  •  LOCAL BETA"
            textSize = 20f
            setTextColor(Color.WHITE)
            setPadding(20)
            gravity = Gravity.CENTER_VERTICAL
        }

        status = TextView(this).apply {
            text = "Prêt • modèle local 0,6B • téléchargement au premier message"
            textSize = 13f
            setTextColor(Color.LTGRAY)
            setPadding(20, 0, 20, 12)
        }

        progress = ProgressBar(this).apply {
            visibility = View.GONE
        }

        transcript = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(16)
        }

        val scroll = ScrollView(this).apply {
            addView(transcript)
        }

        val composer = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(12)
        }

        input = EditText(this).apply {
            hint = "Écris à Blockus…"
            textSize = 16f
            setTextColor(Color.WHITE)
            setHintTextColor(Color.GRAY)
            setBackgroundColor(Color.rgb(25, 27, 32))
            maxLines = 4
            imeOptions = EditorInfo.IME_ACTION_SEND
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
        }

        send = Button(this).apply {
            text = "Envoyer"
            setOnClickListener { submit() }
        }

        input.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_SEND) {
                submit()
                true
            } else false
        }

        composer.addView(input)
        composer.addView(send)
        root.addView(header)
        root.addView(status)
        root.addView(progress)
        root.addView(scroll, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f))
        root.addView(composer)
        setContentView(root)
    }

    private fun submit() {
        val text = input.text.toString().trim()
        if (text.isEmpty() || generationJob?.isActive == true) return

        input.setText("")
        appendMessage("Toi", text, Color.rgb(138, 180, 248))
        setBusy(true)

        generationJob = lifecycleScope.launch {
            try {
                val localChat = ensureChat()
                val answer = withContext(Dispatchers.Default) {
                    localChat.ask(text).completed()
                }
                appendMessage("Blockus", answer, Color.WHITE)
                status.text = "Local • réponse terminée"
            } catch (e: Exception) {
                appendMessage("Blockus", "Erreur locale : " + (e.message ?: e.javaClass.simpleName), Color.rgb(255, 120, 120))
                status.text = "Erreur • regarde le message ci-dessus"
            } finally {
                setBusy(false)
            }
        }
    }

    private suspend fun ensureChat(): Chat {
        chat?.let { return it }
        withContext(Dispatchers.Main) {
            status.text = "Chargement de Blockus local…"
            progress.visibility = View.VISIBLE
        }
        val created = Chat.fromPath(modelPath = modelRef, systemPrompt = systemPrompt)
        chat = created
        withContext(Dispatchers.Main) {
            progress.visibility = View.GONE
            status.text = "Blockus tourne sur le téléphone • hors ligne après téléchargement"
        }
        return created
    }

    private fun setBusy(busy: Boolean) {
        send.isEnabled = !busy
        input.isEnabled = !busy
        progress.visibility = if (busy) View.VISIBLE else View.GONE
        if (busy) status.text = "Blockus génère localement…"
    }

    private fun appendMessage(author: String, message: String, color: Int) {
        val card = TextView(this).apply {
            text = author + "\n" + message
            textSize = 16f
            setTextColor(color)
            setBackgroundColor(Color.rgb(25, 27, 32))
            setPadding(16)
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT).apply {
                setMargins(0, 0, 0, 12)
            }
        }
        transcript.addView(card)
        transcript.post { (transcript.parent as? ScrollView)?.fullScroll(View.FOCUS_DOWN) }
    }

    override fun onDestroy() {
        generationJob?.cancel()
        super.onDestroy()
    }
}