package com.ajustamoinho

import android.os.Bundle
import android.view.View
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.ajustamoinho.databinding.ActivityMainBinding

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding

    companion object {
        const val TARGET_TIME = 28
        const val TOLERANCE = 2
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        setupListeners()
    }

    private fun setupListeners() {
        binding.btnCalcular.setOnClickListener {
            hideKeyboard()
            calcular()
        }

        binding.etTempo.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_DONE) {
                hideKeyboard()
                calcular()
                true
            } else {
                false
            }
        }
    }

    private fun calcular() {
        val input = binding.etTempo.text.toString().trim()

        if (input.isEmpty()) {
            binding.etTempo.error = getString(R.string.erro_campo_vazio)
            return
        }

        val tempoExtracao = input.toIntOrNull()

        if (tempoExtracao == null || tempoExtracao <= 0 || tempoExtracao > 120) {
            binding.etTempo.error = getString(R.string.erro_tempo_invalido)
            return
        }

        val resultado = calcularAjuste(tempoExtracao)
        exibirResultado(resultado)
    }

    private fun calcularAjuste(tempoExtracao: Int): ResultadoAjuste {
        val delta = tempoExtracao - TARGET_TIME
        val absDelta = kotlin.math.abs(delta)

        if (absDelta <= TOLERANCE) {
            return ResultadoAjuste.Perfeito(tempoExtracao)
        }

        val excessoDelta = absDelta - TOLERANCE
        val intensidade = calcularIntensidade(excessoDelta)

        return if (delta < 0) {
            // Saiu mais rápido → moagem grossa → precisa afinar
            ResultadoAjuste.MuitoRapido(tempoExtracao, delta, intensidade)
        } else {
            // Saiu mais devagar → moagem fina → precisa engrossar
            ResultadoAjuste.MuitoLento(tempoExtracao, delta, intensidade)
        }
    }

    private fun calcularIntensidade(excessoDelta: Int): Intensidade {
        return when {
            excessoDelta <= 2 -> Intensidade.LEVE
            excessoDelta <= 4 -> Intensidade.MODERADO
            excessoDelta <= 7 -> Intensidade.FORTE
            else -> Intensidade.INTENSO
        }
    }

    private fun exibirResultado(resultado: ResultadoAjuste) {
        binding.cardResultado.visibility = View.VISIBLE

        when (resultado) {
            is ResultadoAjuste.Perfeito -> {
                binding.ivStatus.setImageResource(R.drawable.ic_check)
                binding.tvStatus.text = getString(R.string.status_perfeito)
                binding.tvStatus.setTextColor(ContextCompat.getColor(this, R.color.cor_perfeito))
                binding.tvDirecao.visibility = View.GONE
                binding.tvIntensidade.visibility = View.GONE
                binding.tvDica.text = getString(R.string.dica_perfeito)
                binding.tvTempo.text = getString(R.string.tempo_extracao, resultado.tempo)
                binding.cardResultado.setCardBackgroundColor(
                    ContextCompat.getColor(this, R.color.card_perfeito)
                )
            }

            is ResultadoAjuste.MuitoRapido -> {
                binding.ivStatus.setImageResource(R.drawable.ic_arrow_up)
                binding.tvStatus.text = getString(R.string.status_rapido)
                binding.tvStatus.setTextColor(ContextCompat.getColor(this, R.color.cor_ajuste))
                binding.tvDirecao.visibility = View.VISIBLE
                binding.tvDirecao.text = getString(R.string.direcao_afinar)
                binding.tvIntensidade.visibility = View.VISIBLE
                binding.tvIntensidade.text = getString(
                    R.string.intensidade_ajuste,
                    resultado.intensidade.descricao,
                    resultado.intensidade.divisoes
                )
                binding.tvDica.text = getString(
                    R.string.dica_rapido,
                    kotlin.math.abs(resultado.delta)
                )
                binding.tvTempo.text = getString(R.string.tempo_extracao, resultado.tempo)
                binding.cardResultado.setCardBackgroundColor(
                    ContextCompat.getColor(this, R.color.card_ajuste)
                )
            }

            is ResultadoAjuste.MuitoLento -> {
                binding.ivStatus.setImageResource(R.drawable.ic_arrow_down)
                binding.tvStatus.text = getString(R.string.status_lento)
                binding.tvStatus.setTextColor(ContextCompat.getColor(this, R.color.cor_ajuste))
                binding.tvDirecao.visibility = View.VISIBLE
                binding.tvDirecao.text = getString(R.string.direcao_engrossar)
                binding.tvIntensidade.visibility = View.VISIBLE
                binding.tvIntensidade.text = getString(
                    R.string.intensidade_ajuste,
                    resultado.intensidade.descricao,
                    resultado.intensidade.divisoes
                )
                binding.tvDica.text = getString(
                    R.string.dica_lento,
                    resultado.delta
                )
                binding.tvTempo.text = getString(R.string.tempo_extracao, resultado.tempo)
                binding.cardResultado.setCardBackgroundColor(
                    ContextCompat.getColor(this, R.color.card_ajuste)
                )
            }
        }
    }

    private fun hideKeyboard() {
        val imm = getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager
        imm.hideSoftInputFromWindow(binding.root.windowToken, 0)
    }
}

sealed class ResultadoAjuste {
    data class Perfeito(val tempo: Int) : ResultadoAjuste()
    data class MuitoRapido(val tempo: Int, val delta: Int, val intensidade: Intensidade) : ResultadoAjuste()
    data class MuitoLento(val tempo: Int, val delta: Int, val intensidade: Intensidade) : ResultadoAjuste()
}

enum class Intensidade(val descricao: String, val divisoes: String) {
    LEVE("Leve", "~1 divisão"),
    MODERADO("Moderado", "~2 divisões"),
    FORTE("Forte", "~3 divisões"),
    INTENSO("Intenso", "4+ divisões")
}
