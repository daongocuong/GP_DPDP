#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <string>
#include <utility>
#include <vector>

namespace py = pybind11;
using Op = std::pair<int, double>;

struct RTreeProgram {
    std::vector<std::string> schema;
    std::vector<Op> code;
    double division_epsilon;

    RTreeProgram(std::vector<std::string> names, std::vector<Op> postfix, double epsilon)
        : schema(std::move(names)), code(std::move(postfix)), division_epsilon(epsilon) {
        if (schema.empty() || schema.size() > 64)
            throw std::invalid_argument("invalid R feature schema");
        if (code.empty() || code.size() > 511)
            throw std::invalid_argument("invalid R postfix program size");
        if (!std::isfinite(division_epsilon) || division_epsilon < 0.0)
            throw std::invalid_argument("invalid protected-division epsilon");
        int level = 0;
        for (const auto& instruction : code) {
            const int op = instruction.first;
            if (op >= 0) {
                if (static_cast<std::size_t>(op) >= schema.size())
                    throw std::invalid_argument("R feature index outside schema");
                ++level;
            } else if (op == -1) {
                ++level;
            } else if (op >= -5) {
                if (--level < 1)
                    throw std::invalid_argument("invalid R postfix expression");
            } else {
                throw std::invalid_argument("invalid R postfix operator");
            }
        }
        if (level != 1)
            throw std::invalid_argument("R postfix expression must produce one value");
    }

    static double safe(double value, long long& saturations) {
        if (!std::isfinite(value))
            throw py::value_error("nonfinite arithmetic/feature");
        if (std::abs(value) > 1e12) {
            ++saturations;
            return std::copysign(1e12, value);
        }
        return value;
    }

    py::tuple evaluate_batch(py::buffer input, std::size_t rows) const {
        const py::buffer_info info = input.request();
        const std::size_t width = schema.size();
        const std::string double_format = py::format_descriptor<double>::format();
        if (info.ndim != 1 || info.itemsize != static_cast<py::ssize_t>(sizeof(double)) ||
            info.format != double_format || info.strides[0] != static_cast<py::ssize_t>(sizeof(double)))
            throw py::value_error("R batch must be a contiguous binary64 buffer");
        if (rows > static_cast<std::size_t>(PY_SSIZE_T_MAX) / width ||
            static_cast<std::size_t>(info.shape[0]) != rows * width)
            throw py::value_error("R batch row count/schema mismatch");

        const auto* data = static_cast<const double*>(info.ptr);
        std::vector<double> scores;
        scores.reserve(rows);
        long long divisions = 0;
        long long saturations = 0;
        const auto started = std::chrono::steady_clock::now();
        for (std::size_t row = 0; row < rows; ++row) {
            double values[64];
            const double* source = data + row * width;
            for (std::size_t col = 0; col < width; ++col)
                values[col] = safe(source[col], saturations);

            double stack[512];
            int level = 0;
            for (const auto& instruction : code) {
                const int op = instruction.first;
                const double constant = instruction.second;
                if (op >= 0) {
                    stack[level++] = values[op];
                } else if (op == -1) {
                    stack[level++] = safe(constant, saturations);
                } else {
                    const double right = stack[--level];
                    double& left = stack[level - 1];
                    if (op == -2)
                        left += right;
                    else if (op == -3)
                        left -= right;
                    else if (op == -4)
                        left *= right;
                    else if (std::abs(right) <= division_epsilon)
                        ++divisions;
                    else
                        left /= right;
                    if (op != -5 || std::abs(right) > division_epsilon)
                        left = safe(left, saturations);
                }
            }
            scores.push_back(stack[0]);
        }
        const auto elapsed = std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now() - started).count();
        return py::make_tuple(scores, divisions, saturations,
                              static_cast<double>(elapsed) * 1e-9);
    }
};

PYBIND11_MODULE(f4rbatch, module) {
    py::class_<RTreeProgram>(module, "RTreeProgram")
        .def(py::init<std::vector<std::string>, std::vector<Op>, double>())
        .def("evaluate_batch", &RTreeProgram::evaluate_batch)
        .def_property_readonly("schema", [](const RTreeProgram& program) { return program.schema; });
}
