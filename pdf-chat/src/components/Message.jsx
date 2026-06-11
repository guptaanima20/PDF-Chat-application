export default function Message({ message }) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex ${isUser ? "justify-end" : "justify-start"} 
                     mb-4`}
    >
      {/* Avatar */}
      {!isUser && (
        <div
          className="w-8 h-8 rounded-full bg-blue-500 
                        flex items-center justify-center 
                        text-white text-sm mr-2 shrink-0"
        >
          AI
        </div>
      )}

      {/* Message Bubble */}
      <div
        className={`max-w-xs lg:max-w-md px-4 py-3 rounded-2xl
                       ${
                         isUser
                           ? "bg-blue-500 text-white rounded-br-sm"
                           : "bg-gray-100 text-gray-800 rounded-bl-sm"
                       }`}
      >
        <p className="text-sm leading-relaxed">{message.content}</p>
      </div>

      {/* User Avatar */}
      {isUser && (
        <div
          className="w-8 h-8 rounded-full bg-gray-400 
                        flex items-center justify-center 
                        text-white text-sm ml-2 shrink-0"
        >
          U
        </div>
      )}
    </div>
  );
}
