`timescale 1ns / 1ps

module spi_master (
    input wire clk,
    input wire start,
    input wire [63:0] tx_data,
    input wire [6:0] bit_length,
    input wire miso,

    output reg mosi = 0,
    output reg sclk = 0,
    output reg cs_n = 1,
    output reg busy = 0,
    output reg done = 0,
    output reg [63:0] rx_data = 0
);

    reg [63:0] tx_shift = 0;
    reg [63:0] rx_shift = 0;

    reg [6:0] bit_count = 0;
    reg [5:0] clk_div = 0;

    reg finishing = 0;

    always @(posedge clk) begin

        done <= 0;

        if (!busy) begin

            sclk <= 0;
            cs_n <= 1;

            if (start &&
                bit_length >= 1 &&
                bit_length <= 64) begin

                busy <= 1;
                cs_n <= 0;

                tx_shift <= tx_data;
                rx_shift <= 0;

                bit_count <= bit_length - 1;
                clk_div <= 0;

                mosi <= tx_data[63];
                finishing <= 0;

            end

        end else begin

            if (clk_div == 49) begin

                clk_div <= 0;

                if (finishing) begin

                    cs_n <= 1;
                    busy <= 0;
                    done <= 1;

                    rx_data <= rx_shift;
                    finishing <= 0;

                end else if (sclk == 0) begin

                    sclk <= 1;

                    rx_shift <= {
                        rx_shift[62:0], miso
                    };

                end else begin

                    sclk <= 0;

                    if (bit_count == 0) begin

                        finishing <= 1;

                    end else begin

                        bit_count <= bit_count - 1;

                        tx_shift <= {
                            tx_shift[62:0], 1'b0
                        };

                        mosi <= tx_shift[62];

                    end
                end

            end else begin

                clk_div <= clk_div + 1;

            end
        end
    end

endmodule

