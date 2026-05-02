<table>
<caption>Table 7: Model performance on quantitative reason- ing datasets. For majority voting, we use the same setup as Minerva, with k = 256 samples for MATH and k = 100 for GSM8k (Minerva 540B uses k = 64 for MATH and and k = 40 for GSM8k). LLaMA-65B outperforms Minerva 62B on GSM8k, although it has not been fine-tuned on mathematical data.</caption>
<tr>
<th></th>
<th></th>
<th>MATH</th>
<th>+maj1@k</th>
<th>GSM8k</th>
<th>+maj1@k</th>
</tr>
<tr>
<td rowspan="3">PaLM</td>
<td>8B</td>
<td>1.5</td>
<td>-</td>
<td>4.1</td>
<td>-</td>
</tr>
<tr>
<td>62B</td>
<td>4.4</td>
<td>-</td>
<td>33.0</td>
<td>-</td>
</tr>
<tr>
<td>540B</td>
<td>8.8</td>
<td>-</td>
<td>56.5</td>
<td>-</td>
</tr>
<tr>
<td rowspan="3">Minerva</td>
<td>8B</td>
<td>14.1</td>
<td>25.4</td>
<td>16.2</td>
<td>28.4</td>
</tr>
<tr>
<td>62B</td>
<td>27.6</td>
<td>43.4</td>
<td>52.4</td>
<td>68.5</td>
</tr>
<tr>
<td>540B</td>
<td>33.6</td>
<td>50.3</td>
<td>68.5</td>
<td>78.5</td>
</tr>
<tr>
<td rowspan="4">LLaMA</td>
<td>7B</td>
<td>2.9</td>
<td>6.9</td>
<td>11.0</td>
<td>18.1</td>
</tr>
<tr>
<td>13B</td>
<td>3.9</td>
<td>8.8</td>
<td>17.8</td>
<td>29.3</td>
</tr>
<tr>
<td>33B</td>
<td>7.1</td>
<td>15.2</td>
<td>35.6</td>
<td>53.1</td>
</tr>
<tr>
<td>65B</td>
<td>10.6</td>
<td>20.5</td>
<td>50.9</td>
<td>69.7</td>
</tr>
</table>


docstring. The model needs to generate a Python
program that fits the description and satisfies the
test cases. In Table 8, we compare the pass@1
scores of our models with existing language mod-
els that have not been finetuned on code, namely
PaLM and LaMDA (Thoppilan et al., 2022). PaLM
and LLaMA were trained on datasets that contain
a similar number of code tokens.

As show in Table 8, for a similar number
of parameters, LLaMA outperforms other gen-
eral models such as LaMDA and PaLM, which
are not trained or finetuned specifically for code.
LLaMA with 13B parameters and more outper-
forms LaMDA 137B on both HumanEval and
MBPP. LLaMA 65B also outperforms PaLM 62B,
even when it is trained longer. The pass@1 results
reported in this table were obtained by sampling
with temperature 0.1. The pass@100 and pass@80
metrics were obtained with temperature 0.8. We
use the same method as Chen et al. (2021) to obtain
unbiased estimates of the pass@k.

It is possible to greatly improve the performance
on code by finetuning models on code-specific to-
kens. For instance, PaLM-Coder (Chowdhery et al.,
2022) increases the pass@1 score of PaLM on Hu-
manEval from 26.2% for PaLM to 36%. Other
models trained specifically for code also perform
better than general models on these tasks (Chen
et al., 2021; Nijkamp et al., 2022; Fried et al., 2022).
Finetuning on code tokens is, however, beyond the

scope of this paper.


<table>
<caption>Table 8: Model performance for code generation. We report the pass@ score on HumanEval and MBPP. Hu- manEval generations are done in zero-shot and MBBP with 3-shot prompts similar to Austin et al. (2021). The values marked with * are read from figures in Chowdh- ery et al. (2022).</caption>
<tr>
<th rowspan="2">pass@</th>
<th rowspan="2">Params</th>
<th colspan="2">HumanEval</th>
<th colspan="2">MBPP</th>
</tr>
<tr>
<th>@1</th>
<th>@100</th>
<th>@1</th>
<th>@80</th>
</tr>
<tr>
<td>LaMDA</td>
<td>137B</td>
<td>14.0</td>
<td>47.3</td>
<td>14.8</td>
<td>62.4</td>
</tr>
<tr>
<td>PaLM</td>
<td>8B</td>
<td>3.6*</td>
<td>18.7*</td>
<td>5.0*</td>
<td>35.7*</td>
</tr>
<tr>
<td>PaLM</td>
<td>62B</td>
<td>15.9</td>
<td>46.3*</td>
<td>21.4</td>
<td>63.2*</td>
</tr>
<tr>
<td>PaLM-cont</td>
<td>62B</td>
<td>23.7</td>
<td>-</td>
<td>31.2</td>
<td>-</td>
</tr>
<tr>
<td>PaLM</td>
<td>540B</td>
<td>26.2</td>
<td>76.2</td>
<td>36.8</td>
<td>75.0</td>
</tr>
<tr>
<td rowspan="4">LLaMA</td>
<td>7B</td>
<td>10.5</td>
<td>36.5</td>
<td>17.7</td>
<td>56.2</td>
</tr>
<tr>
<td>13B</td>
<td>15.8</td>
<td>52.5</td>
<td>22.0</td>
<td>64.0</td>
</tr>
<tr>
<td>33B</td>
<td>21.7</td>
<td>70.7</td>
<td>30.2</td>
<td>73.4</td>
</tr>
<tr>
<td>65B</td>
<td>23.7</td>
<td>79.3</td>
<td>37.7</td>
<td>76.8</td>
</tr>
</table>


# 3.6 Massive Multitask Language Understanding

The massive multitask language understanding
benchmark, or MMLU, introduced by Hendrycks
et al. (2020) consists of multiple choice questions
covering various domains of knowledge, includ-
ing humanities, STEM and social sciences. We
evaluate our models in the 5-shot setting, using the
examples provided by the benchmark, and report
results in Table 9. On this benchmark, we observe
that the LLaMA-65B is behind both Chinchilla-
70B and PaLM-540B by a few percent in average,
and across most domains. A potential explanation
is that we have used a limited amount of books
and academic papers in our pre-training data, i.e.,
ArXiv, Gutenberg and Books3, that sums up to only
177GB, while these models were trained on up to
2TB of books. This large quantity of books used
by Gopher, Chinchilla and PaLM may also explain
why Gopher outperforms GPT-3 on this benchmark,
while it is comparable on other benchmarks.


# 3.7 Evolution of performance during training

During training, we tracked the performance of our
models on a few question answering and common
sense benchmarks, and report them in Figure 2.
On most benchmarks, the performance improves
steadily, and correlates with the training perplexity
of the model (see Figure 1). The exceptions are
SIQA and WinoGrande. Most notably, on SIQA,
