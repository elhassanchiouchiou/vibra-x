`timescale 1ns / 1ps

module rms_calculator (
    input wire clk,
    input wire filter_valid,

    input wire signed [12:0] x_filtered,
    input wire signed [12:0] y_filtered,
    input wire signed [12:0] z_filtered,

    output reg [15:0] rms_value = 0,
    output reg [15:0] peak_value = 0,
    output reg rms_valid = 0
);

    wire [25:0] x_square;
    wire [25:0] y_square;
    wire [25:0] z_square;

    assign x_square = x_filtered * x_filtered;
    assign y_square = y_filtered * y_filtered;
    assign z_square = z_filtered * z_filtered;

    wire [27:0] energy;

    assign energy = {2'b0, x_square}
                  + {2'b0, y_square}
                  + {2'b0, z_square};

    reg [35:0] accumulator = 0;
    reg [7:0] sample_count = 0;
    reg [27:0] peak_energy = 0;

    reg [27:0] rms_target = 0;
    reg [27:0] peak_target = 0;

    reg [13:0] rms_root = 0;
    reg [13:0] peak_root = 0;

    reg [3:0] sqrt_bit = 0;
    reg calculating = 0;

    wire [13:0] rms_trial;
    wire [13:0] peak_trial;

    assign rms_trial = rms_root | (14'd1 << sqrt_bit);
    assign peak_trial = peak_root | (14'd1 << sqrt_bit);

    wire [27:0] rms_test;
    wire [27:0] peak_test;

    assign rms_test = rms_trial * rms_trial;
    assign peak_test = peak_trial * peak_trial;

    wire [35:0] total_energy;

    assign total_energy = accumulator + {8'b0, energy};

    always @(posedge clk) begin

        rms_valid <= 0;

        // Accumulation of 256 samples

        if (filter_valid) begin

            if (sample_count == 255) begin

                rms_target <= total_energy >> 8;

                peak_target <= (energy > peak_energy)
                             ? energy : peak_energy;

                accumulator <= 0;
                sample_count <= 0;
                peak_energy <= 0;

                rms_root <= 0;
                peak_root <= 0;

                sqrt_bit <= 13;
                calculating <= 1;

            end else begin

                accumulator <= total_energy;
                sample_count <= sample_count + 1;

                if (energy > peak_energy)
                    peak_energy <= energy;

            end
        end

        // Integer square root

        if (calculating) begin

            if (rms_test <= rms_target)
                rms_root <= rms_trial;

            if (peak_test <= peak_target)
                peak_root <= peak_trial;

            if (sqrt_bit == 0) begin

                rms_value <= (rms_test <= rms_target)
                           ? rms_trial : rms_root;

                peak_value <= (peak_test <= peak_target)
                            ? peak_trial : peak_root;

                calculating <= 0;
                rms_valid <= 1;

            end else begin

                sqrt_bit <= sqrt_bit - 1;

            end
        end
    end

endmodule
