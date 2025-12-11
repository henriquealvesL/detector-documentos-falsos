import React, { useState } from "react";
import {
  Upload,
  FileText,
  CheckCircle,
  AlertCircle,
  Loader2,
  Download,
  Shield,
  ShieldCheck,
  ShieldAlert,
  Sparkles,
} from "lucide-react";

const DocumentScanner = () => {
  const [documentFile, setDocumentFile] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [error, setError] = useState(null);

  const handleFileChange = (event, setFile) => {
    const file = event.target.files[0];
    if (file) {
      setFile(file);
      setError(null);
      setAnalysisResult(null);
    }
  };

  const handleAnalysis = async () => {
    if (!documentFile) return;

    setIsLoading(true);
    setError(null);
    setAnalysisResult(null);

    try {
      const formData = new FormData();
      formData.append("documento", documentFile);

      const response = await fetch("http://localhost:8000/analyze/", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(
          errorData.detail || "Ocorreu um erro ao processar a solicitação.",
        );
      }

      const data = await response.json();
      console.log("Resposta da API:", data);
      setAnalysisResult(data);
    } catch (err) {
      console.error(err);
      setError(err.message || "Erro de conexão com o servidor.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-xl p-8 max-w-3xl w-full">
        <div className="text-center mb-10">
          <h1 className="text-3xl font-bold text-slate-800 mb-2">
            Verificar Documento
          </h1>
          <p className="text-slate-500">
            Verifique a autenticidade de documentos nacionais.
          </p>
        </div>

        <div className="mb-8">
          {/* Área de Upload: Documento (Largura Total) */}
          <div className="w-full">
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Documento Suspeito
            </label>
            <div className="relative group">
              <input
                type="file"
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10"
                onChange={(e) => handleFileChange(e, setDocumentFile)}
                accept="jpg,.jpeg,.png"
              />
              <div
                className={`border-2 border-dashed rounded-xl p-12 text-center transition-all duration-200 ${
                  documentFile
                    ? "border-indigo-500 bg-indigo-50"
                    : "border-slate-300 hover:border-indigo-400 hover:bg-slate-50"
                }`}
              >
                <div className="flex flex-col items-center justify-center gap-4">
                  {documentFile ? (
                    <>
                      <div className="p-4 bg-indigo-100 rounded-full text-indigo-600">
                        <FileText size={48} />
                      </div>
                      <div>
                        <p className="font-medium text-indigo-900 text-lg truncate max-w-[300px]">
                          {documentFile.name}
                        </p>
                        <p className="text-sm text-indigo-600">
                          Pronto para análise
                        </p>
                      </div>
                    </>
                  ) : (
                    <>
                      <div className="p-4 bg-slate-100 rounded-full text-slate-400 group-hover:text-indigo-500 group-hover:bg-indigo-50 transition-colors">
                        <Upload size={48} />
                      </div>
                      <div>
                        <p className="font-medium text-slate-700 text-lg">
                          Clique ou arraste o documento
                        </p>
                        <p className="text-sm text-slate-400">JPG ou PNG</p>
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Botão de Ação */}
        <button
          onClick={handleAnalysis}
          disabled={!documentFile || isLoading}
          className={`w-full py-4 px-6 rounded-xl font-semibold text-lg flex items-center justify-center gap-3 transition-all duration-200 shadow-lg shadow-indigo-200
            ${
              !documentFile
                ? "bg-slate-200 text-slate-400 cursor-not-allowed shadow-none"
                : "bg-indigo-600 hover:bg-indigo-700 text-white hover:shadow-indigo-300 hover:-translate-y-0.5 active:translate-y-0"
            }`}
        >
          {isLoading ? (
            <>
              <Loader2 className="animate-spin" />
              Gerando Laudo...
            </>
          ) : (
            <>Gerar Laudo de Autenticidade</>
          )}
        </button>

        {error && (
          <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-xl flex items-start gap-3 text-red-700 animate-in fade-in slide-in-from-bottom-2">
            <AlertCircle className="shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Erro na análise</p>
              <p className="text-sm">{error}</p>
            </div>
          </div>
        )}

        {analysisResult && (
          <div className="mt-8 animate-in fade-in slide-in-from-bottom-4">
            <div className="bg-white rounded-2xl shadow-xl border border-slate-100 overflow-hidden">
              <div className="p-6 border-b border-slate-100 bg-slate-50/50 flex items-center justify-between">
                <h3 className="text-xl font-bold text-slate-800 flex items-center gap-2">
                  <ShieldCheck className="text-indigo-600" />
                  Análise de Conformidade Documental
                </h3>
                <div className="flex gap-3">
                  <button
                    onClick={() => {
                      setDocumentFile(null);
                      setAnalysisResult(null);
                    }}
                    className="text-sm font-medium text-slate-600 hover:text-slate-800 px-4 py-2 rounded-lg hover:bg-slate-100 transition-colors"
                  >
                    Nova Análise
                  </button>
                  <button
                    onClick={async () => {
                      if (analysisResult?.pdf_download_url) {
                        try {
                          const fileUrl = `http://localhost:8000${analysisResult.pdf_download_url}`;
                          const response = await fetch(fileUrl);
                          const blob = await response.blob();
                          const url = window.URL.createObjectURL(blob);
                          const link = document.createElement("a");
                          link.href = url;
                          link.download = analysisResult.pdf_download_url
                            .split("/")
                            .pop();
                          document.body.appendChild(link);
                          link.click();
                          window.URL.revokeObjectURL(url);
                          document.body.removeChild(link);
                        } catch (e) {
                          console.error("Erro no download:", e);
                          window.open(
                            `http://localhost:8000${analysisResult.pdf_download_url}`,
                            "_blank",
                          );
                        }
                      }
                    }}
                    disabled={!analysisResult?.pdf_download_url}
                    className="text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 px-4 py-2 rounded-lg transition-colors flex items-center gap-2 shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    <Download size={16} />
                    Baixar Laudo Oficial (PDF)
                  </button>
                </div>
              </div>

              <div className="p-8">
                <div className="flex flex-col md:flex-row gap-8 items-center justify-center mb-8">
                  {/* Score Section */}
                  <div className="relative w-48 h-48 flex items-center justify-center shrink-0">
                    {/* Simple SVG Circle for Score */}
                    <svg className="w-full h-full transform -rotate-90">
                      <circle
                        cx="96"
                        cy="96"
                        r="88"
                        stroke="currentColor"
                        strokeWidth="12"
                        fill="transparent"
                        className="text-slate-100"
                      />
                      <circle
                        cx="96"
                        cy="96"
                        r="88"
                        stroke="currentColor"
                        strokeWidth="12"
                        fill="transparent"
                        strokeDasharray={2 * Math.PI * 88}
                        strokeDashoffset={
                          2 *
                          Math.PI *
                          88 *
                          (1 - analysisResult.authenticity_score / 100)
                        }
                        className={`${
                          analysisResult.authenticity_score >= 80
                            ? "text-emerald-500"
                            : analysisResult.authenticity_score >= 50
                            ? "text-amber-500"
                            : "text-red-500"
                        } transition-all duration-1000 ease-out`}
                        strokeLinecap="round"
                      />
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center">
                      <span className="text-4xl font-bold text-slate-800">
                        {analysisResult.authenticity_score}%
                      </span>
                      <span className="text-xs text-slate-500 uppercase tracking-wide font-semibold mt-1">
                        Score
                      </span>
                    </div>
                  </div>

                  {/* Verdict Section */}
                  <div className="text-center md:text-left max-w-md">
                    <p className="text-sm font-medium text-slate-500 uppercase tracking-wider mb-2">
                      Veredito Final
                    </p>
                    <h2
                      className={`text-3xl font-bold mb-3 ${
                        analysisResult.authenticity_score >= 80
                          ? "text-emerald-600"
                          : analysisResult.authenticity_score >= 50
                          ? "text-amber-600"
                          : "text-red-600"
                      }`}
                    >
                      {analysisResult.verdict}
                    </h2>
                    <p className="text-slate-600 leading-relaxed">
                      A análise identificou{" "}
                      <span className="font-semibold text-slate-900">
                        {analysisResult.detected_elements?.length || 0}
                      </span>{" "}
                      elementos de segurança no documento.
                      {analysisResult.authenticity_score >= 80
                        ? " O documento apresenta fortes indícios de autenticidade baseados nos padrões oficiais."
                        : " Recomenda-se cautela e verificação manual adicional devido à ausência de elementos chave."}
                    </p>
                  </div>
                </div>

                {/* AI Narrative Report */}
                {analysisResult.report_text && (
                  <div className="mb-8 bg-slate-50 rounded-xl p-6 border border-slate-100">
                    <h4 className="font-semibold text-slate-800 mb-3 flex items-center gap-2">
                      <Sparkles size={18} className="text-indigo-500" />
                      Análise Detalhada (IA)
                    </h4>
                    <p className="text-slate-600 text-sm leading-relaxed whitespace-pre-line">
                      {analysisResult.report_text}
                    </p>
                  </div>
                )}

                <div className="border-t border-slate-100 pt-8">
                  <h4 className="font-semibold text-slate-800 mb-6 flex items-center gap-2">
                    <FileText size={20} className="text-slate-400" />
                    Evidências Detectadas
                  </h4>

                  <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {analysisResult.detected_elements?.map((element, idx) => (
                      <div
                        key={idx}
                        className="flex items-center gap-3 p-4 rounded-xl bg-slate-50 border border-slate-100 hover:border-indigo-100 transition-colors"
                      >
                        <div
                          className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
                            analysisResult.authenticity_score >= 80
                              ? "bg-emerald-100 text-emerald-600"
                              : "bg-indigo-100 text-indigo-600"
                          }`}
                        >
                          <CheckCircle size={16} />
                        </div>
                        <span className="font-medium text-slate-700 text-sm">
                          {element}
                        </span>
                      </div>
                    ))}

                    {(!analysisResult.detected_elements ||
                      analysisResult.detected_elements.length === 0) && (
                      <div className="col-span-full p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 flex items-center gap-3">
                        <AlertCircle size={20} />
                        <span>
                          Nenhum elemento de autenticidade foi identificado
                          visualmente.
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default DocumentScanner;
