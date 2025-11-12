// script.js (SEM ALTERAÇÕES SIGNIFICATIVAS, apenas adição da opção "instituicao" no HTML)

// Variável para o campo de especificação "Outro"
const outroCampoDiv = document.getElementById('outroCampo');
const areaAtuacaoSelect = document.getElementById('areaAtuacao');
const mensagemElement = document.getElementById('mensagem');

// 1. Lógica para exibir/ocultar o campo "Outro"
areaAtuacaoSelect.addEventListener('change', function() {
    // Se o valor for 'outro', exibe o campo
    if (this.value === 'outro')
    {
        outroCampoDiv.style.display = 'block';
        document.getElementById('outroEspecifique').setAttribute('required', 'required');
    } else {
        // Se o valor for qualquer outra opção (incluindo 'instituicao'), esconde o campo
        outroCampoDiv.style.display = 'none';
        document.getElementById('outroEspecifique').removeAttribute('required');
    }
});

// 2. Lógica do Formulário
document.getElementById('cadastroForm').addEventListener('submit', async function(event)
{
    event.preventDefault(); // Impede o recarregamento da página

    const nome = document.getElementById('nome').value;
    const sobrenome = document.getElementById('sobrenome').value;
    const cep = document.getElementById('cep').value;
    let areaAtuacao = areaAtuacaoSelect.value;
    
    // Se a área for 'outro', usa o valor especificado
    if (areaAtuacao === 'outro') {
        const outroEspecifique = document.getElementById('outroEspecifique').value;
        if (!outroEspecifique)
        {
            mensagemElement.textContent = "Por favor, especifique a área de atuação.";
            mensagemElement.style.color = '#dc3545'; // Cor de erro
            return;
        }
        areaAtuacao = `Outro:${outroEspecifique}`;
    }
    // NOTA: Se areaAtuacao for 'instituicao', ele segue com esse valor normalmente.

    // Cria o objeto de dados a ser enviado para o Back-End
    const novoUsuario =
    {
        nome: nome,
        sobrenome: sobrenome,
        cep: cep,
        areaAtuacao: areaAtuacao,
        // Envia a data de cadastro para ser salva no Back-End
        dataCadastro: new Date().toLocaleString()
    };

    // --- Comunicação com o Back-End (Flask) ---
    try
    {
        const response = await fetch('/api/cadastro',
        {
            method: 'POST',
            headers:
            {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(novoUsuario) // Converte o objeto para JSON string
        });

        const data = await response.json();

        if (response.ok)
        { // Status 200-299
            mensagemElement.textContent = `Cadastro de ${nome} ${sobrenome} realizado com sucesso! Dados salvos no SQLite.`;
            mensagemElement.style.color = '#28a745';
            // Limpa o formulário e esconde o campo "Outro"
            this.reset();
            outroCampoDiv.style.display = 'none'; 
        } else {
            // Se o servidor retornar um erro (e.g., 400, 500)
            mensagemElement.textContent = `Erro ao cadastrar: ${data.erro || 'Erro desconhecido'}`;
            mensagemElement.style.color = '#dc3545';
        }

    } catch (error)
    {
        console.error('Erro de rede ou na requisição:', error);
        mensagemElement.textContent = 'Erro de comunicação com o servidor. Verifique se o Flask está rodando.';
        mensagemElement.style.color = '#dc3545';
    }
});